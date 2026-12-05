# Notes for coding agents

Bouncer checks scraped web content before it reaches an LLM and flags junk
(block pages, CAPTCHAs, login walls, empty shells). Read README.md and
CONTRIBUTING.md first. Several agents may work on this repo at once, each in its
own git worktree, so stay inside the files your task names.

## Setup

```bash
bash scripts/setup-worktree.sh          # macOS / Linux / Git Bash
powershell -File scripts/setup-worktree.ps1   # Windows
```

It makes `.venv`, installs `.[dev]`, turns on the secret-scanning pre-commit
hook and sets this repo's commit identity.

## Checks (all must pass before you say you're done)

```bash
ruff format . && ruff check . && mypy
pytest -q
python benchmarks/eval_corpus.py --max-fp 0
python benchmarks/external.py --max-fp 0
python scripts/check_secrets.py
```

`external.py` clones public fixtures into `.cache/` the first time.

## Rules

- **Commits**: short messages (one line, under ~60 characters). Author and
  committer must be `JustinYu092 <JustinYu092@users.noreply.github.com>` (the
  setup script sets this). Do not add `Co-Authored-By`, "Generated with", or
  any other AI attribution line.
- **Never commit secrets or personal data**: API keys, tokens, emails, phone
  numbers, IP addresses, raw scraped responses (`runs/`, `crawl/`). Trim corpus
  samples to what the rule needs and scrub them.
- **No adult sites** in URL lists, samples or tests.
- **False positives are worse than misses.** A rule that blocks any good corpus
  sample does not ship. When you add a rule, add the bad sample that needs it and,
  if you can, a good page that almost matches.
- Keep the core dependency-free apart from PyYAML. Benchmarks may use more.
- **CHANGELOG.md**: add one line at the end of the `[Unreleased]` list. Don't
  touch released sections.
- Don't push to `main`, tag, or create releases. Commit on your worktree's
  branch; the maintainer reviews and merges.

## Where things are

- `src/bouncer/core.py`: `check()`; detector order is status → YAML rules →
  login redirect → off-site redirect → JS shell → emptiness.
- `src/bouncer/rules/generic/*.yaml`, `rules/sites/*.yaml`: rule files
  (format at the top of `src/bouncer/rules.py`). Site rules run first, then
  higher confidence first.
- `corpus/labels.yaml` + `corpus/bad|good/`: labeled samples.
- `benchmarks/crawl.py`: headless-Chromium crawler used by the "Collect pages"
  GitHub workflow; `benchmarks/run_urls.py`: same through Firecrawl.
- `tasks/`: briefs for parallel work. One task per worktree.
