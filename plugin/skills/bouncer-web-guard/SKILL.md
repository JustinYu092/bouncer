---
name: bouncer-web-guard
description: This skill should be used when the user asks to "add bouncer to my agent", "filter blocked pages", "stop my agent reading CAPTCHA pages", "guard my scraping tool", "write a bouncer rule", or is building or debugging an AI agent that fetches web pages (Firecrawl, Tavily, requests) and needs to filter block pages, CAPTCHAs, login walls and empty responses, or to fix a page Bouncer got wrong.
metadata:
  version: "0.1.0"
---

# Bouncer: keep junk web responses out of an agent's context

Bouncer (https://github.com/JustinYu092/bouncer, MIT, Python 3.10+) checks fetched content locally and says whether it is worth sending to an LLM. Scrapers and search APIs often return "200 OK" with a Cloudflare challenge, CAPTCHA, login wall, consent wall, soft 404 or empty JS shell; Bouncer catches these so the agent doesn't pay to read them or retry.

Use this skill for two jobs: adding Bouncer to an agent codebase, and fixing a page Bouncer got wrong.

## Job 1: add Bouncer to an agent

1. Install: `pip install git+https://github.com/JustinYu092/bouncer` (not on PyPI yet). Its only dependency is PyYAML. Add it to the project's dependency file the same way.
2. Find every place the agent turns fetched web content into model input: tool functions that scrape, search-result handlers, retrieval loaders. Integrate at that boundary, not deeper.
3. Pick the lightest integration that fits:
   - A tool function, including `async def`: decorate it with `@bouncer.guard`. Junk becomes a short note telling the agent not to retry, which also breaks retry loops. Pass `url_arg=` if the URL parameter isn't named `url`. Strings, Firecrawl-style documents and search-hit lists are checked. For any other shape, pass `content_getter=` that returns the text to check (or `None` to skip).
   - Firecrawl: `bouncer.adapters.firecrawl.check_document(doc)` accepts the SDK object or raw API JSON.
   - Tavily: `kept, dropped = bouncer.adapters.tavily.filter_results(resp)`; request `include_raw_content=True` so full pages get checked.
   - httpx, sync or async (same response type): `bouncer.adapters.httpx.check_response(resp)`. Pass `follow_redirects=True` so the check sees the page you landed on.
   - requests: `bouncer.adapters.requests.check_response(resp)`. Redirects are followed by default. The adapter reads the status, headers, requested URL and final URL for you.
   - Anything else: `v = bouncer.check(text, url=url, status_code=status, headers=headers)`, then use `v.ok`. Pass url and status whenever available: site rules need the URL, and status codes are the cheapest signal.
4. Start in `mode="warn"` when adding Bouncer to an agent already in production: nothing is blocked, and `v.flagged` shows what would be. Switch to the default block mode once the warnings look right.
5. Turn on logging with `bouncer.configure("bouncer.jsonl")` or the `BOUNCER_LOG` environment variable. Logs hold metadata only, never page content. Summarize with `bouncer report bouncer.jsonl --credit-price <USD per call> --llm-price <USD per million input tokens>`; ask the user for their real prices instead of relying on the defaults.
6. Tell the user which calls are now guarded and in which mode.

Don't wrap content the agent didn't fetch from the web (user messages, local files): the rules are tuned for web responses.

## Job 2: fix a miss or a false positive

1. Get the response the scraper actually returned (raw HTML or markdown), its URL and status code. Run `bouncer check page.html --url <url> --status <code>` and read the verdict, including `rule_id`.
2. False positive (a real page withheld): open the rule named by `rule_id` in `src/bouncer/rules/`. Usually the fix is a lower `max_length` or a more specific marker. Don't delete a rule without checking what else it catches.
3. Miss (junk passed): write a rule.
   - Prefer markers only a block page contains (vendor markup such as `cf-browser-verification`, a specific page title) over generic phrases ("access denied").
   - Give generic phrases a tight `max_length`, because a long article can mention the same words. For vendor-only markup or an exact challenge title, set `unbounded: true` and omit `max_length`.
   - Put generic patterns in `rules/generic/` and one-site patterns in `rules/sites/` with `url_contains`.
   - Categories: http_error, rate_limited, blocked, captcha, login_wall, paywall, consent, js_shell, not_found, empty.
4. Add a trimmed sample to `corpus/bad/` (or `corpus/good/` for a false positive) and its label to `corpus/labels.yaml`. Keep only what the decision needs; strip names, emails and long copyrighted text. Where possible, also add a good page that almost matches the new rule.
5. Verify in this order and show the user the numbers:
   - `pytest -q`
   - `python benchmarks/eval_corpus.py --max-fp 0`
   - `python benchmarks/external.py --max-fp 0` (real pages from other open-source projects, cloned into `.cache/` at run time and never copied into the repo)

   A rule that blocks any good page is not done.

## Rules of thumb

- A false positive is worse than a miss: withholding a real page silently loses information, while a miss only costs tokens. When unsure, set confidence below the 0.7 threshold so the finding warns instead of blocks.
- Raw responses saved while measuring (for example under `runs/`) contain other sites' content. Keep them out of commits.
- Never put the user's scraper API keys into code or chat; read them from environment variables.
