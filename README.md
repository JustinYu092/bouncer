<h1 align="center"><img src="./bouncer-banner.svg" width="100%" alt="Bouncer — an article passes and a login wall is blocked, even when both return HTTP 200 OK." /></h1>

<p align="center">Catch CAPTCHAs, login walls, and empty pages before they reach your LLM.</p>

<p align="center">
  <a href="#get-started"><strong>Get started →</strong></a> &nbsp;·&nbsp;
  <a href="#three-ways-to-use-it">Python API</a> &nbsp;·&nbsp;
  <a href="#accuracy">Benchmarks</a> &nbsp;·&nbsp;
  <a href="https://github.com/JustinYu092/bouncer/releases">Releases</a>
</p>

### Check a saved page

Example verdict for a saved Cloudflare challenge page:

```console
$ bouncer check page.html
BLOCK blocked (0.97): Cloudflare "checking your browser" challenge page
```

## Get started

<details>
<summary><strong>Connect via MCP</strong></summary>

Claude Code, Cursor, Windsurf or any MCP client. Needs [uv](https://docs.astral.sh/uv/).

```bash
claude mcp add bouncer -- uvx --from git+https://github.com/JustinYu092/bouncer --with mcp bouncer-mcp
```

Other clients, in their MCP config:

```json
{ "mcpServers": { "bouncer": { "command": "uvx",
  "args": ["--from", "git+https://github.com/JustinYu092/bouncer", "--with", "mcp", "bouncer-mcp"] } } }
```

Tools: `check_content` (check fetched HTML/markdown/text), `check_file` (check a saved page), `list_rules`.

</details>

<details>
<summary><strong>Claude plugin</strong></summary>

Two skills plus the MCP server:

```
/plugin marketplace add JustinYu092/bouncer
/plugin install bouncer@bouncer
```

</details>

<details>
<summary><strong>Skills only</strong></summary>

Claude Code, Codex, Cursor and other agents that read skills:

```bash
npx skills add JustinYu092/bouncer
```

</details>

<details>
<summary><strong>Command line</strong></summary>

No install required:

```bash
uvx --from git+https://github.com/JustinYu092/bouncer bouncer check page.html --url https://example.com
```

</details>

<details>
<summary><strong>Python library</strong></summary>

```bash
pip install git+https://github.com/JustinYu092/bouncer
```

</details>

<details>
<summary><strong>Your first prompt</strong></summary>

```
Scrape these five URLs, check each page with Bouncer before reading it, and summarize only
the real pages. List the ones Bouncer rejected and why.
```

</details>

## Three ways to use it

### 1. Check text yourself

```python
from bouncer import check

verdict = check(page_text, url=url, status_code=status)
if verdict.ok:
    answer = llm(page_text)
else:
    print(verdict)  # BLOCK blocked (0.97): Cloudflare "checking your browser" challenge page
```

Use `check()`. It returns a `Verdict`:

| field | meaning |
| --- | --- |
| `ok` | pass it to the LLM? |
| `flagged` | did anything match? (in `mode="warn"`, `ok` stays True) |
| `category` | `blocked`, `captcha`, `login_wall`, `paywall`, `consent`, `js_shell`, `not_found`, `rate_limited`, `http_error`, `empty` |
| `reason`, `confidence`, `rule_id` | why |

### 2. Guard a tool

The agent gets a short note instead of the junk, so it stops retrying. Sync and async tools both work, with or without arguments (`@guard` or `@guard(mode="warn")`):

```python
from bouncer import guard

@guard
def fetch_page(url: str) -> str:
    ...

@guard
async def fetch_page_async(url: str) -> str:
    ...
```

A string return is checked as-is; any other shape is returned unchanged by default.

To also check structured results, opt in with `structured=True`: a Firecrawl-style document (`markdown` / `html` / `rawHtml`, dict or SDK object, including a `{"data": ...}` document or list) and a search response (`{"results": [...]}` or a list of hits or page strings) are then checked too. Good hits are kept; if every checked hit is junk, the note is returned instead of an empty list. It is off by default because it treats any item with a `content`, `text` or `body` string as a fetched page, which would drop short items from lists that aren't web pages (comments, chat messages).

Or pass `content_getter=` to pull text out of a custom result. Return the text to check, or `None` to skip:

```python
@guard(content_getter=lambda page: page["payload"]["html"])
def fetch_custom(url: str) -> dict:
    ...
```

The URL used for site rules is the `url_arg` keyword (default `url`). Otherwise the first `http` URL among the positional arguments is used, then a keyword argument whose value is an `http` URL.

### 3. Use an adapter

```python
from bouncer.adapters.firecrawl import check_document
v = check_document(firecrawl.scrape(url, formats=["markdown"]))

from bouncer.adapters.tavily import filter_results
kept, dropped = filter_results(tavily.search(q, include_raw_content=True))

import httpx
from bouncer.adapters.httpx import check_response

# Sync and async clients return the same Response type.
# follow_redirects=True so the check sees the page you landed on.
with httpx.Client(follow_redirects=True) as client:
    v = check_response(client.get(url))

import requests
from bouncer.adapters.requests import check_response

v = check_response(requests.get(url))
```

`check_response` reads the status code, response headers, the URL you asked for and the final URL after redirects, and passes them to `check()`. httpx and requests are optional extras. The adapters take the response object you already have. From git:

```bash
pip install "bouncer-ai[httpx,requests] @ git+https://github.com/JustinYu092/bouncer"
```

## Cost reporting

Enable metadata-only logging to estimate wasted scraping credits and avoided LLM tokens.

```python
import bouncer
bouncer.configure("bouncer.jsonl")    # or set BOUNCER_LOG=bouncer.jsonl
```

```bash
bouncer report bouncer.jsonl --credit-price 0.00083 --llm-price 3.0
```

```
Checked:  48,210
Flagged:  6,920 (14.4%)   withheld from LLM: 6,610
By category:
  blocked          4,110
  empty            1,870
  login_wall         940
Paid for junk (est.):     $5.74
LLM tokens avoided (est.): 31,000,000  (~$93.00)
```

(Illustrative numbers. Run it on your own logs.)

## Accuracy

> **External benchmark snapshot:** 22 / 22 challenge or block pages caught; 0 / 131 real content pages blocked. These results apply only to the tested fixtures, not all websites.

**Real pages saved by other open-source projects** (`python benchmarks/external.py`):

| set | source | result |
| --- | --- | --- |
| 22 real Cloudflare / Sucuri challenge, CAPTCHA and block pages (2015–2021) | test fixtures of three MIT-licensed cloudscraper ports | 22 caught (100%) |
| 131 real web pages (news, blogs, docs, wikis) | Mozilla Readability's test pages (Apache-2.0) | 0 blocked (0%) |

The script clones those repos into `.cache/` at run time; nothing from them is copied
into this repo. Labels come from the source projects' file names. CI runs it and fails
on any false positive.

The first run of this benchmark caught only 14 of 22. Real Cloudflare pages park
obfuscated JavaScript in hidden elements, which inflated the "visible text" length past
the rules' limits. Bouncer now ignores `display:none`, `visibility:hidden` and `hidden`
elements, and Cloudflare-only markup has its own rule.

Limits: these block pages are old and all from one vendor family. Newer Cloudflare
Turnstile pages, DataDome, PerimeterX, login walls and consent walls are covered only by
the hand-written samples in `corpus/` (`python benchmarks/eval_corpus.py`: 38 junk,
18 tricky good pages), which were written alongside the rules. `benchmarks/run_urls.py`
scrapes a URL list through Firecrawl and saves every response so new misses can be
labeled and added.

## Writing a rule

```yaml
# src/bouncer/rules/generic/cloudflare-challenge.yaml
id: generic/cloudflare-challenge
category: blocked
description: Cloudflare "checking your browser" challenge page
confidence: 0.97
max_length: 600          # only match pages with at most this much visible text
match:
  any:
    - contains: "checking your browser before accessing"
    - regex: "<title>\\s*just a moment\\.\\.\\.\\s*</title>"
```

`max_length` is what keeps false positives down: a long article that mentions
"captcha" is not a CAPTCHA page.

`unbounded: true` matches at any length, and that rule leaves `max_length` out.
Reserve it for a marker ordinary writing does not contain: Cloudflare's `cf-chl`
token, a `/cdn-cgi/challenge-platform/` challenge script (not the `scripts/jsd`
beacon real pages include), a `<title>` whose entire text is `Just a moment...`,
DataDome's challenge host, PerimeterX's `px-captcha` widget, or Akamai's
`errors.edgesuite.net` block page. A sentence that says "Just a moment..." or
names Cloudflare stays on a length cap, or matches nothing.

Site-only rules add `url_contains: [example.com]` and live in `rules/sites/`.
See [CONTRIBUTING.md](CONTRIBUTING.md).

## How it decides

```mermaid
flowchart LR
    accTitle: How Bouncer checks a fetched page
    accDescr: A local check returns one of three outcomes. Pass sends content onward, warn keeps content with a finding, and block returns a short verdict.
    page([Fetched page]) --> gate{{Bouncer}}
    gate --> pass["Pass · Send to model"]
    gate --> warn["Warn · Keep with finding"]
    gate --> block["Block · Return verdict"]
    classDef gateStyle fill:#134e4a,stroke:#2dd4bf,color:#ffffff,stroke-width:3px
    classDef passStyle fill:#dcfce7,stroke:#15803d,color:#14532d
    classDef warnStyle fill:#fef3c7,stroke:#b45309,color:#78350f
    classDef blockStyle fill:#ffe4e6,stroke:#be123c,color:#881337
    class gate gateStyle
    class pass passStyle
    class warn warnStyle
    class block blockStyle
```

1. Status code and known block headers (`cf-mitigated: challenge`)
2. YAML rules, site-specific first
3. App shells: script tags but almost no text
4. Empty or near-empty text

The first finding above `threshold` (default 0.7) sets the category. Everything found is in `verdict.findings`.

## Status

Early-stage project. Python only. Not yet on PyPI; the package name is not final.
Install from a [release](https://github.com/JustinYu092/bouncer/releases) wheel or from git.

Releases: pushing a `v*` tag publishes a GitHub release with the wheel and the Claude
plugin attached. A patch release also goes out automatically once 20 new labeled
samples land in `corpus/` (see `.github/workflows/auto-release.yml`).

## License

[MIT](LICENSE).

