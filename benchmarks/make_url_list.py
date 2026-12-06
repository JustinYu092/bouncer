"""Build a fair URL sample for benchmarks/run_urls.py.

Source: the Chrome UX Report (CrUX) top-sites lists, published monthly as CSV in
https://github.com/zakird/crux-top-lists (origins people actually visit in Chrome,
bucketed by popularity rank; global or per country). Bouncer's authors don't pick the sites: the script
draws them at random from each popularity tier with a fixed seed, so anyone can
regenerate the exact same list.

    python benchmarks/make_url_list.py                 # writes benchmarks/urls/crux-sample.txt
    python benchmarks/make_url_list.py --per-tier 100 --seed 7
    python benchmarks/make_url_list.py --tiers 1000 10000 100000 1000000 --per-tier 125 \
        --seed 20261205 --exclude benchmarks/urls/crux-sample.txt --out benchmarks/urls/crux-batch2.txt
    python benchmarks/make_url_list.py --country us ca --per-tier 1430 --tiers 1000 5000 10000 50000 \
        100000 500000 1000000 --out benchmarks/urls/na-10k.txt     # sites popular in the US and Canada

Excluded before sampling:
  - adult sites: the Block List Project's porn list (public domain,
    github.com/blocklistproject/Lists, fetched at run time) plus a keyword match
  - login / account / mail / auth subdomains and social networks whose pages
    need an account (scraping them means personal data or a login wall by design)
"""

from __future__ import annotations

import argparse
import csv
import gzip
import random
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache" / "external" / "crux-top-lists-zakird"
BLOCK_CACHE = ROOT / ".cache" / "external" / "blocklistproject"
BLOCK_REPO = "https://github.com/blocklistproject/Lists"
REPO = "https://github.com/zakird/crux-top-lists"
GLOBAL_FILE = "data/global/current.csv.gz"

TIERS = [1000, 10000, 100000]  # sample from rank <= 1k, 1k-10k, 10k-100k

ADULT = re.compile(
    r"porn|xxx|xnxx|xvideo|xhamster|sex|hentai|nsfw|onlyfans|fap|nude|erotic|escort|"
    r"camgirl|chaturbate|stripchat|bongacams|livejasmin|spankbang|redtube|youporn|brazzers|"
    r"milf|boobs|adult|18\+|jav|rule34|e-hentai|nhentai|pussy|tits|fuck|slut|cumshot|blowjob|anal|bdsm|fetish|lesbian|gay(?!ming)|18comic|doujin|manhwa18|doublelist|hookup|avtub|toon\d|girlsthread|lover\.pp|rainbow-ch|imgsrc|leakzone|eroxx|hotpic|affairs|listcrawler|xhwebsite|xhamster|xhopen|bokep|jilbab|hentai|ecchi",
    re.I,
)
ACCOUNT_SUBDOMAIN = re.compile(
    r"^(login|signin|account|accounts|auth|sso|id|my|mail|webmail|portal|secure)\.", re.I
)
NEEDS_ACCOUNT = {
    "facebook.com",
    "instagram.com",
    "linkedin.com",
    "x.com",
    "twitter.com",
    "tiktok.com",
    "snapchat.com",
    "whatsapp.com",
    "messenger.com",
    "discord.com",
    "slack.com",
    "web.telegram.org",
    "outlook.live.com",
    "mail.google.com",
    "chatgpt.com",
    "claude.ai",
}


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(CACHE), *args], check=True, capture_output=True, text=True
    ).stdout


def fetch(country: str | None = None) -> Path:
    """Path to the global list, or to the newest monthly list for a country code."""
    if not (CACHE / ".git").exists():
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "git",
                "clone",
                "-q",
                "--depth",
                "1",
                "--filter=blob:none",
                "--no-checkout",
                REPO,
                str(CACHE),
            ],
            check=True,
        )
    if country:
        months = _git("ls-tree", "--name-only", "HEAD", f"data/country/{country}/").split()
        if not months:
            raise SystemExit(f"no CrUX list for country {country!r}")
        file = max(months)
    else:
        file = GLOBAL_FILE
    if not (CACHE / file).exists():
        # In this blobless clone the first checkout of a file can fetch the blob and
        # still fail with "unable to read sha1 file" (seen with Git for Windows);
        # the blob is local by then, so one retry succeeds.
        try:
            _git("checkout", "HEAD", "--", file)
        except subprocess.CalledProcessError:
            _git("checkout", "HEAD", "--", file)
    return CACHE / file


def fetch_blocklist() -> set:
    path = BLOCK_CACHE / "porn.txt"
    if not path.exists():
        BLOCK_CACHE.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "git",
                "clone",
                "-q",
                "--depth",
                "1",
                "--filter=blob:none",
                "--sparse",
                BLOCK_REPO,
                str(BLOCK_CACHE),
            ],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(BLOCK_CACHE), "sparse-checkout", "set", "--no-cone", "/porn.txt"],
            check=True,
        )
    hosts = set()
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            parts = line.split()
            if len(parts) >= 2 and not line.startswith("#"):
                hosts.add(parts[1].lower())
    return hosts


BLOCKED: set = set()


def allowed(origin: str) -> bool:
    host = urlparse(origin).hostname or ""
    if ADULT.search(host) or ACCOUNT_SUBDOMAIN.match(host):
        return False
    labels = host.split(".")
    if any(".".join(labels[i:]) in BLOCKED for i in range(len(labels) - 1)):
        return False
    return not any(host == d or host.endswith("." + d) for d in NEEDS_ACCOUNT)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-tier", type=int, default=170)
    ap.add_argument("--seed", type=int, default=20261204)
    ap.add_argument("--tiers", type=int, nargs="+", default=TIERS)
    ap.add_argument(
        "--country",
        nargs="*",
        default=[],
        help="two-letter codes (us ca ...): sample sites popular there instead of worldwide",
    )
    ap.add_argument(
        "--exclude",
        type=Path,
        nargs="*",
        default=[],
        help="URL lists already run (skip these origins)",
    )
    ap.add_argument("--out", type=Path, default=ROOT / "benchmarks" / "urls" / "crux-sample.txt")
    args = ap.parse_args()

    # An origin popular in several of the countries keeps its best (lowest) rank.
    best: dict[str, int] = {}
    sources = []
    for path in [fetch(c.lower()) for c in args.country] or [fetch()]:
        sources.append(path.relative_to(CACHE).as_posix())
        with gzip.open(path, "rt", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                o, r = row["origin"], int(row["rank"])
                best[o] = min(r, best.get(o, r))
    by_rank: dict[int, list[str]] = {}
    for o, r in best.items():
        by_rank.setdefault(r, []).append(o)

    BLOCKED.update(fetch_blocklist())
    seen = set()
    for f in args.exclude:
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.startswith("#"):
                seen.add(line.strip().rstrip("/"))
    rng = random.Random(args.seed)
    picked, lines = [], []
    excluded = 0
    for tier in args.tiers:
        pool = sorted(o for o in by_rank.get(tier, []) if o.rstrip("/") not in seen)
        ok = [o for o in pool if allowed(o)]
        excluded += len(pool) - len(ok)
        sample = sorted(rng.sample(ok, min(args.per_tier, len(ok))))
        picked.extend(sample)
        lines.append(f"# tier rank<={tier}: {len(sample)} of {len(ok)} allowed origins")
        lines.extend(o + "/" for o in sample)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    header = [
        f"# Random sample of Chrome UX Report top sites (github.com/zakird/crux-top-lists: {', '.join(sources)})",
        "# Generated by benchmarks/make_url_list.py "
        + " ".join(
            ([f"--country {' '.join(args.country)}"] if args.country else [])
            + [f"--tiers {' '.join(map(str, args.tiers))}", f"--per-tier {args.per_tier}"]
            + [f"--seed {args.seed}"]
            + (
                [f"--exclude {' '.join(f.as_posix() for f in args.exclude)}"]
                if args.exclude
                else []
            )
        ),
        "# Homepages only; adult sites (blocklist + keywords) and login/account pages excluded.",
    ]
    args.out.write_text("\n".join(header + lines) + "\n", encoding="utf-8")
    print(f"wrote {len(picked)} URLs to {args.out} ({excluded} excluded by the rules)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
