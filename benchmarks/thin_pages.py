"""Measure the pages bouncer marks js_shell in a crawl: empty shells or thin but real?

`shell/script-heavy` flags pages with scripts, under 200 visible characters and raw
HTML more than 4x the text. Some of those are tiny real homepages. This script
records simple signals for every js_shell page so we can see whether they separate
the two kinds. It only reads crawl output (benchmarks/crawl.py) and changes nothing.

    python benchmarks/thin_pages.py crawl/                       # counts + crawl/thin-pages.jsonl
    python benchmarks/thin_pages.py crawl/ --sample 50 --seed 1  # previews to label by hand
    python benchmarks/thin_pages.py crawl/ --labels docs/thin-pages.md   # how well signals separate

Labels are read from the markdown table in docs/thin-pages.md: rows of the form
`| n | url | empty shell / thin but real | reason |`. The per-page output stays in
crawl/, which is never committed (it holds scraped text).
"""

from __future__ import annotations

import argparse
import gzip
import json
import random
import re
import sys
from collections import Counter
from collections.abc import Callable, Iterator
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import bouncer  # noqa: E402
from bouncer.text import visible_text  # noqa: E402

# Stored HTML cut short; summary() in crawl.py skips re-checking these too.
MAX_RECHECK = 400_000

LINK_RE = re.compile(r"<a\b[^>]*\bhref\s*=\s*[\"']?(?!#|javascript:)[^\s\"'>]", re.I)
MAIN_RE = re.compile(r"<(main|article)\b|\brole\s*=\s*[\"']?main\b", re.I)
WORDS = {
    "price": re.compile(r"[$€£]\s?\d|\d\s?(?:usd|eur|€)\b", re.I),
    "phone": re.compile(r"(?:\+?1[\s.-]?)?\(?\b\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b"),
    "menu": re.compile(r"\bmenu\b", re.I),
    "contact": re.compile(r"\bcontact\b", re.I),
}
LABELS = ("empty shell", "thin but real")
LABEL_ROW = re.compile(r"^\|\s*\d+\s*\|\s*(\S+)\s*\|\s*(empty shell|thin but real)\s*\|", re.I)


def records(crawl: Path) -> Iterator[dict]:
    for f in sorted(crawl.glob("**/shard-*.jsonl.gz")):
        with gzip.open(f, "rt", encoding="utf-8") as fh:
            for line in fh:
                yield json.loads(line)


def measure(r: dict) -> dict | None:
    """Re-check one crawled page with the current rules; return signals if js_shell."""
    html = r["html"]
    if r.get("truncated") or len(html) >= MAX_RECHECK:
        category, rule = r.get("category"), r.get("rule")
    else:
        v = bouncer.check(
            html,
            url=r["url"],
            final_url=r.get("final"),
            status_code=r.get("status"),
            headers=r.get("headers") or {},
            mode="warn",
        )
        category, rule = v.category, v.rule_id
    if category != "js_shell":
        return None
    text, scripts = visible_text(html)
    final = r.get("final") or r["url"]
    return {
        "url": r["url"],
        "final": final,
        "path": urlparse(final).path or "/",
        "off_site": urlparse(final).hostname != urlparse(r["url"]).hostname,
        "status": r.get("status"),
        "rule": rule,
        "title": r.get("title") or "",
        "visible_len": len(text),
        "html_len": len(html),
        "scripts": scripts,
        "links": len(LINK_RE.findall(html)),
        "main": bool(MAIN_RE.search(html)),
        "words": sorted(k for k, rx in WORDS.items() if rx.search(text)),
        "preview": text[:300],
    }


def collect(crawl: Path) -> tuple[list[dict], int]:
    rows, fetched = [], 0
    for r in records(crawl):
        if "html" not in r:
            continue
        fetched += 1
        m = measure(r)
        if m:
            rows.append(m)
    return rows, fetched


def quantiles(xs: list[int]) -> str:
    if not xs:
        return "-"
    s = sorted(xs)
    q = [s[min(len(s) - 1, int(p * len(s)))] for p in (0.1, 0.25, 0.5, 0.75, 0.9)]
    return "p10 {} / p25 {} / median {} / p75 {} / p90 {}".format(*q)


def report(rows: list[dict], fetched: int) -> None:
    print(f"fetched pages: {fetched}   js_shell: {len(rows)}")
    for rule, n in Counter(r["rule"] for r in rows).most_common():
        print(f"  {rule:<32}{n:>6}")
    sh = [r for r in rows if r["rule"] == "shell/script-heavy"]
    if not sh:
        return
    print(f"\nshell/script-heavy ({len(sh)} pages)")
    print("  visible chars:", quantiles([r["visible_len"] for r in sh]))
    print("  links:        ", quantiles([r["links"] for r in sh]))
    bands = Counter(
        "0"
        if r["visible_len"] == 0
        else "1-49"
        if r["visible_len"] < 50
        else "50-99"
        if r["visible_len"] < 100
        else "100-199"
        for r in sh
    )
    print(
        "  visible bands:", ", ".join(f"{k}: {bands[k]}" for k in ("0", "1-49", "50-99", "100-199"))
    )
    print(f"  <main>/<article>: {sum(r['main'] for r in sh)}")
    print(f"  final path not '/': {sum(r['path'] not in ('/', '') for r in sh)}")
    print(f"  final host differs: {sum(r['off_site'] for r in sh)}")
    for w in WORDS:
        print(f"  word {w:<8}: {sum(w in r['words'] for r in sh)}")
    print(f"  any content word: {sum(bool(r['words']) for r in sh)}")


def read_labels(path: Path) -> dict[str, str]:
    labels = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = LABEL_ROW.match(line.strip())
        if m:
            labels[m.group(1).strip("<>`")] = m.group(2).lower()
    return labels


SIGNALS: dict[str, Callable[[dict], bool]] = {
    "visible >= 50": lambda r: r["visible_len"] >= 50,
    "visible >= 100": lambda r: r["visible_len"] >= 100,
    "links >= 3": lambda r: r["links"] >= 3,
    "links >= 5": lambda r: r["links"] >= 5,
    "<main>/<article>": lambda r: r["main"],
    "any content word": lambda r: bool(r["words"]),
    "phone or price": lambda r: "phone" in r["words"] or "price" in r["words"],
    "visible >= 50 and links >= 3": lambda r: r["visible_len"] >= 50 and r["links"] >= 3,
    "visible >= 50 and content word": lambda r: r["visible_len"] >= 50 and bool(r["words"]),
    "links >= 3 and content word": lambda r: r["links"] >= 3 and bool(r["words"]),
}


def evaluate(rows: list[dict], labels: dict[str, str]) -> None:
    by_url = {r["url"]: r for r in rows}
    labeled = [(by_url[u], lab) for u, lab in labels.items() if u in by_url]
    missing = [u for u in labels if u not in by_url]
    n_real = sum(lab == "thin but real" for _, lab in labeled)
    print(
        f"\nlabeled: {len(labeled)} (thin but real {n_real}, empty shell {len(labeled) - n_real})"
    )
    if missing:
        print(f"  {len(missing)} labeled URLs are no longer js_shell / not in this crawl")
    print("\nEach signal read as 'this is thin but real, do not flag':")
    print(f"  {'signal':<34}{'real caught':>12}{'shells let through':>20}{'precision':>11}")
    for name, fn in SIGNALS.items():
        tp = sum(fn(r) and lab == "thin but real" for r, lab in labeled)
        fp = sum(fn(r) and lab == "empty shell" for r, lab in labeled)
        prec = f"{tp / (tp + fp):.0%}" if tp + fp else "-"
        print(f"  {name:<34}{f'{tp}/{n_real}':>12}{f'{fp}/{len(labeled) - n_real}':>20}{prec:>11}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("crawl", type=Path, nargs="?", default=ROOT / "crawl")
    ap.add_argument("--out", type=Path, help="per-page JSONL (default: <crawl>/thin-pages.jsonl)")
    ap.add_argument("--sample", type=int, default=0, help="print N random js_shell pages to label")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--labels", type=Path, help="markdown file with the label table")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):  # page text on a cp1252 Windows console
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    rows, fetched = collect(args.crawl)
    out = args.out or args.crawl / "thin-pages.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    report(rows, fetched)
    print(f"\nper-page signals: {out}")

    if args.sample:
        pick = random.Random(args.seed).sample(
            sorted(rows, key=lambda r: r["url"]), min(args.sample, len(rows))
        )
        print(f"\n== random {len(pick)} (seed {args.seed})")
        for i, r in enumerate(pick, 1):
            print(
                f"{i:>3} {r['url']} -> {r['path']} | {r['rule']} | len {r['visible_len']} "
                f"links {r['links']} main {int(r['main'])} words {','.join(r['words']) or '-'} "
                f"| {r['title'][:60]!r} | {r['preview'][:200]!r}"
            )
    if args.labels:
        evaluate(rows, read_labels(args.labels))
    return 0


if __name__ == "__main__":
    sys.exit(main())
