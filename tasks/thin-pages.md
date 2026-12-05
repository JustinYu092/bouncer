# Task: measure "thin but real" pages flagged as js_shell

Read AGENTS.md first and follow it. This task **measures and reports**; it does
not change rules.

## Problem
`shell/script-heavy` flags pages with scripts, under 200 visible characters and
raw HTML more than 4x the text. In the 10k crawl some of these are tiny real
homepages (a restaurant page with a menu link and a phone number, ~100 chars),
not empty shells. We need numbers before deciding whether to change anything.

## Do
1. Write `benchmarks/thin_pages.py` that reads crawl output
   (`crawl/**/shard-*.jsonl.gz`, format in `benchmarks/crawl.py`) and, for every
   page bouncer marks `js_shell`, records: visible length, number of links,
   whether there's a `<main>`/`<article>`, words that look like content (prices,
   phone-like patterns, "menu", "contact"), and the final URL path.
2. Get data: `gh run list -w collect.yml` then
   `gh run download <id> -p 'crawl-shard-*' -D crawl/<id>` for the newest
   successful full run. Never commit anything under `crawl/`.
3. Read a random 50 of the `js_shell` pages' previews yourself and label each
   "empty shell" or "thin but real". Report how well simple signals separate them.
4. Write `docs/thin-pages.md`: counts, the 50-page labels (URL + label + one-line
   reason, no page text), and 1 to 3 options with their trade-offs. Recommend
   one, but leave the decision to the maintainer.

## Files
`benchmarks/thin_pages.py`, `docs/thin-pages.md`. Nothing else.

## Done means
The script runs on the downloaded crawl, ruff passes on it, and the report is
written.
