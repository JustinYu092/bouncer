# Contributing

The most useful thing you can send is **a page Bouncer got wrong**.

## Report a miss (no code)

Open an issue with the template:

- **Junk that got through**: the URL, what came back (paste the text or HTML; remove anything personal) and which scraper or API returned it.
- **Good page that got blocked**: the URL and the `rule_id` from the verdict.

## Add a rule

1. Save a sample of the junk page to `corpus/bad/<name>.html` (or `.md`/`.txt`). Keep only what's needed; strip names, emails and long copyrighted text.
2. Add it to `corpus/labels.yaml` with the category you expect.
3. Add a rule file under `src/bouncer/rules/generic/` (common to many sites) or `src/bouncer/rules/sites/` (one site, with `url_contains`).
4. Set `max_length` as low as the sample allows. For vendor markup or an exact challenge title that ordinary pages do not contain, set `unbounded: true` and leave `max_length` out, so a padded page still matches.
5. Run:

```bash
pip install -e ".[dev]"
pytest
python benchmarks/eval_corpus.py --max-fp 0
```

A rule that blocks any good sample will not be merged. If you can, also add a good page that *almost* matches your rule (an article mentioning the same words) to `corpus/good/`.

## Categories

`http_error`, `rate_limited`, `blocked`, `captcha`, `login_wall`, `paywall`, `consent`, `js_shell`, `not_found`, `empty`.
Need a new one? Open an issue first.

## Secrets and personal data

Never commit API keys, tokens, scraped raw responses (`runs/`) or anyone's personal details.
Turn on the pre-commit check once per clone:

```bash
git config core.hooksPath scripts/hooks
```

CI runs the same scan over every file and every commit, and GitHub push protection is on.

## Code changes

Keep the core dependency-free apart from PyYAML. Adapters must not import the tool they adapt.

Lint, types, and coverage (the same commands CI runs):

```bash
pip install -e ".[dev]"
ruff check .
ruff format --check .
mypy
pytest -q --cov=bouncer --cov-report=term-missing
python benchmarks/eval_corpus.py --max-fp 0
```

`ruff format` rewrites layout in place. `mypy` type-checks the `bouncer` package. Coverage is a report, not a failing threshold.
