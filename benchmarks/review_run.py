"""Re-check a finished run_urls.py run with the current rules and list pages to review.

python benchmarks/review_run.py runs/full
python benchmarks/review_run.py runs/crux-batch2 --all

Reads runs/<name>/raw/*.json (never the API key: run_urls.py doesn't save it) and
writes runs/<name>/review.json. Prints every flagged page, then the passed pages
that look most like junk (short, or with error/login/captcha words), so a human
can label them. Nothing here touches the network.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bouncer.adapters.firecrawl import check_document  # noqa: E402
from bouncer.text import visible_text  # noqa: E402

HINTS = re.compile(
    r"error|denied|blocked|forbidden|captcha|robot|human|verify|security check|sign in|log ?in|"
    r"password|unavailable|not available|maintenance|expired|for sale|parked|suspended|seized|"
    r"closed|redirect|something went wrong|try again|cookies|javascript|enable js",
    re.I,
)


def rows(run: Path):
    for f in sorted((run / "raw").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        r = d.get("response") or {}
        if not r.get("success"):
            continue
        data = r.get("data") or {}
        meta = data.get("metadata") or {}
        md = data.get("markdown") or ""
        v = check_document(data)
        text, _ = visible_text(md)
        yield {
            "id": f.stem,
            "url": d.get("url"),
            "final": meta.get("url"),
            "title": meta.get("title"),
            "status": meta.get("statusCode"),
            "len": len(text),
            "verdict": v.category if v.flagged else "ok",
            "blocked": not v.ok,
            "rule": v.rule_id,
            "preview": text[:500],
        }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path)
    ap.add_argument(
        "--all", action="store_true", help="list every passed page, not only suspicious ones"
    )
    args = ap.parse_args()
    out = list(rows(args.run))
    (args.run / "review.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(
        f"{len(out)} pages; "
        + ", ".join(f"{k} {v}" for k, v in Counter(r["verdict"] for r in out).most_common())
    )
    print("\n== flagged")
    for r in out:
        if r["verdict"] != "ok":
            print(f"{r['verdict']:<13} {r['rule'] or '':<30} {r['url']}")
    print("\n== passed, worth a look")
    for r in sorted(out, key=lambda r: r["len"]):
        if r["verdict"] == "ok" and (
            args.all or r["len"] < 400 or HINTS.search(r["preview"][:300])
        ):
            print(f"{r['len']:>6}  {r['url']}  | {(r['title'] or '')[:50]} | {r['preview'][:120]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
