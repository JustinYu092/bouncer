"""Collect real pages with a headless browser, for free, and check them with bouncer.

This is the keyless counterpart of run_urls.py: instead of a paid scraping API it
opens each homepage in headless Chromium (Playwright), the way many agent tools
do, and keeps what came back. It runs in GitHub Actions (.github/workflows/collect.yml),
split into shards so 10,000 sites take well under an hour.

    pip install -e . playwright && python -m playwright install chromium
    python benchmarks/crawl.py run benchmarks/urls/na-10k.txt --shard 0 --shards 20 --out crawl/
    python benchmarks/crawl.py summary crawl/            # counts + crawl/review.json
    python benchmarks/crawl.py show crawl/ https://example.com/   # one page, to make a sample

Manners: one visit per site (homepage only), robots.txt is honoured, at most
--concurrency pages at once. Pages that look like adult content are not kept.
Raw pages stay in the run's artifacts (deleted after two weeks) and are never
committed; trimmed samples go into corpus/ only after a person reviews them.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import gzip
import json
import re
import sys
import time
import urllib.robotparser
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import bouncer  # noqa: E402
from bouncer.text import visible_text  # noqa: E402

MAX_HTML = 1_500_000
HINTS = re.compile(
    r"error|denied|blocked|forbidden|captcha|robot|human|verify|security check|sign in|log ?in|"
    r"password|unavailable|not available|maintenance|expired|for sale|parked|suspended|seized|"
    r"closed|redirect|something went wrong|try again|javascript|enable js|access",
    re.I,
)
KEEP_HEADERS = ("server", "cf-mitigated", "x-datadome", "x-amz-cf-pop", "content-type", "location")
ADULT_TEXT = re.compile(
    r"\bporn|\bxxx\b|\bsex\b|sexy|nude|nsfw|\bescort|onlyfans|hentai|camgirl|live cams|"
    r"adults? only|18\+|over 18|age verification|you must be 18|erotic",
    re.I,
)


def read_urls(path: Path) -> list[str]:
    return [
        line.strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]


async def robots_ok(ctx, url: str) -> bool:
    origin = "{0.scheme}://{0.netloc}".format(urlparse(url))
    try:
        resp = await ctx.request.get(origin + "/robots.txt", timeout=10_000, max_redirects=3)
    except Exception:
        return True  # unreachable robots.txt: no rules to follow
    if resp.status >= 400:
        return True
    rp = urllib.robotparser.RobotFileParser()
    rp.parse((await resp.text()).splitlines())
    return rp.can_fetch("*", url)


async def visit(browser, url: str, timeout_ms: int) -> dict:
    rec: dict = {"url": url}
    t0 = time.monotonic()
    ctx = await browser.new_context(ignore_https_errors=False)
    try:
        if not await robots_ok(ctx, url):
            rec["skipped"] = "robots"
            return rec
        page = await ctx.new_page()
        resp = await page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
        # give client-side pages a moment to render, as a scraper would
        with contextlib.suppress(Exception):
            await page.wait_for_load_state("networkidle", timeout=8_000)
        # lone surrogates (broken emoji) can't be written as UTF-8
        html = (await page.content()).encode("utf-8", "replace").decode("utf-8")
        title = (await page.title()).encode("utf-8", "replace").decode("utf-8")
        text, _ = visible_text(html)
        if ADULT_TEXT.search(title + " " + text[:3000]):
            rec["skipped"] = "adult"
            return rec
        headers = {k: v for k, v in (resp.headers if resp else {}).items() if k in KEEP_HEADERS}
        rec.update(
            final=page.url,
            status=resp.status if resp else None,
            headers=headers,
            title=title,
            html=html[:MAX_HTML],
            truncated=len(html) > MAX_HTML,
        )
        v = bouncer.check(
            html,
            url=url,
            final_url=page.url,
            status_code=rec["status"],
            headers=headers,
            mode="warn",
        )
        rec.update(category=v.category, rule=v.rule_id, blocked=v.confidence >= 0.7 and v.flagged)
    except Exception as e:
        rec["error"] = (type(e).__name__ + ": " + str(e).splitlines()[0])[:300]
    finally:
        rec["ms"] = int((time.monotonic() - t0) * 1000)
        await ctx.close()
    return rec


async def run(args) -> int:
    from playwright.async_api import async_playwright

    urls = read_urls(args.urls)[args.shard :: args.shards]
    if args.limit:
        urls = urls[: args.limit]
    args.out.mkdir(parents=True, exist_ok=True)
    out = args.out / f"shard-{args.shard:03d}.jsonl.gz"
    sem = asyncio.Semaphore(args.concurrency)
    done = Counter()

    async with async_playwright() as p:
        browser = await p.chromium.launch()

        async def one(u: str) -> dict:
            async with sem:
                rec = await asyncio.wait_for(
                    visit(browser, u, args.timeout * 1000), args.timeout + 30
                )
                done["ok" if "html" in rec else rec.get("skipped") or "error"] += 1
                return rec

        with gzip.open(out, "wt", encoding="utf-8") as f:
            for coro in asyncio.as_completed([one(u) for u in urls]):
                try:
                    rec = await coro
                except Exception as e:  # visit() itself hung
                    rec = {"error": "timeout: " + type(e).__name__}
                    done["error"] += 1
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        await browser.close()
    print(
        f"shard {args.shard}: {len(urls)} URLs, " + ", ".join(f"{k} {v}" for k, v in done.items())
    )
    return 0


def summary(args) -> int:
    rows = []
    for f in sorted(args.dir.glob("**/shard-*.jsonl.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            rows.extend(json.loads(line) for line in fh)
    fetched = [r for r in rows if "html" in r]
    for r in fetched:  # re-check with the rules as they are now, not as they were at crawl time
        if r.get("truncated") or len(r["html"]) >= 400_000:
            continue  # stored HTML is cut short; the crawl-time verdict saw the whole page
        v = bouncer.check(
            r["html"],
            url=r["url"],
            final_url=r.get("final"),
            status_code=r.get("status"),
            headers=r.get("headers") or {},
            mode="warn",
        )
        r.update(category=v.category, rule=v.rule_id, blocked=v.flagged and v.confidence >= 0.7)
    cats = Counter(r.get("category") or "ok" for r in fetched)
    blocked = sum(1 for r in fetched if r.get("blocked"))
    skipped = Counter(r["skipped"] for r in rows if r.get("skipped"))
    errors = sum(1 for r in rows if r.get("error"))
    lines = [
        f"URLs: {len(rows)}   fetched: {len(fetched)}   errors: {errors}   "
        f"skipped: {', '.join(f'{k} {v}' for k, v in skipped.items()) or 'none'}",
        f"Flagged: {sum(v for k, v in cats.items() if k != 'ok')}   withheld from LLM: {blocked}"
        + (f" ({blocked / len(fetched):.1%})" if fetched else ""),
        "",
        "By category:",
        *(f"  {k:<18}{v:>6}" for k, v in cats.most_common() if k != "ok"),
    ]
    text = "\n".join(lines)
    print(text)
    (args.dir / "summary.txt").write_text(text + "\n", encoding="utf-8")
    review = []
    for r in fetched:
        t, _ = visible_text(r["html"])
        review.append(
            {
                k: r.get(k)
                for k in ("url", "final", "status", "title", "category", "rule", "blocked")
            }
            | {"len": len(t), "preview": t[:500]}
        )
    (args.dir / "review.json").write_text(
        json.dumps(review, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    # Printed too, so the list can be read from the job log.
    print("\n== flagged")
    for r in sorted(review, key=lambda r: (r["category"] or "", r["url"])):
        if r["category"]:
            b = "BLOCK" if r["blocked"] else "warn "
            pv = r["preview"][:100].replace("\n", " ")
            print(
                f"{b} {r['category']:<12} {r['rule'] or '':<28} {r['url']} -> "
                f"{(r['final'] or '')[:80]} | {r['len']} | {(r['title'] or '')[:40]} | {pv}"
            )
    print("\n== passed, worth a look")
    for r in sorted(review, key=lambda r: r["len"]):
        if not r["category"] and (r["len"] < 400 or HINTS.search(r["preview"][:300])):
            pv = r["preview"][:140].replace("\n", " ")
            print(f"{r['len']:>6} {r['status']} {r['url']} | {(r['title'] or '')[:50]} | {pv}")
    return 0


def show(args) -> int:
    """Print chosen pages (HTML trimmed) as JSON lines, to turn into corpus samples."""
    want = {u.rstrip("/") for u in args.urls}
    for f in sorted(args.dir.glob("**/shard-*.jsonl.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                if (r.get("url") or "").rstrip("/") in want and "html" in r:
                    r["html"] = r["html"][: args.max_html]
                    print("SAMPLE " + json.dumps(r, ensure_ascii=False))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("urls", type=Path)
    r.add_argument("--out", type=Path, default=Path("crawl"))
    r.add_argument("--shard", type=int, default=0)
    r.add_argument("--shards", type=int, default=1)
    r.add_argument("--limit", type=int, default=0)
    r.add_argument("--concurrency", type=int, default=8)
    r.add_argument("--timeout", type=int, default=30, help="seconds per page")
    s = sub.add_parser("summary")
    s.add_argument("dir", type=Path)
    w = sub.add_parser("show")
    w.add_argument("dir", type=Path)
    w.add_argument("urls", nargs="+")
    w.add_argument("--max-html", type=int, default=60_000)
    args = ap.parse_args()
    if args.cmd == "run":
        return asyncio.run(run(args))
    return summary(args) if args.cmd == "summary" else show(args)


if __name__ == "__main__":
    sys.exit(main())
