"""Runs offline: check text, guard a tool, check an HTTP response, then report."""

from types import SimpleNamespace

import bouncer
from bouncer import check, guard
from bouncer.adapters.httpx import check_response

bouncer.configure("bouncer.jsonl")  # optional: log metadata for `bouncer report`

# 1. Check any text you fetched
blocked = "<html><title>Just a moment...</title><body>Checking your browser before accessing shop.com</body></html>"
article = (
    "Sourdough starters are a mix of flour and water colonised by wild yeast and bacteria. " * 4
)

for page in (blocked, article):
    v = check(page, url="https://shop.example.com/item", source="demo")
    print(v)  # BLOCK blocked (0.97): Cloudflare ... / OK
    if v.ok:
        pass  # send page to your LLM


# 2. Guard a tool so junk never reaches the agent's context.
#    Async tools are awaited. Firecrawl documents and search hits are checked too.
@guard
def fetch_page(url: str) -> str:
    return blocked  # pretend this called a scraper


print(fetch_page("https://shop.example.com/item"))
# [bouncer] The fetched content was withheld: blocked (...). Do not retry ...

# 3. Check an HTTP response in one call. httpx and requests responses both work;
#    this stand-in has the same attributes (status, headers, final URL, request URL).
resp = SimpleNamespace(
    status_code=403,
    headers={},
    text=blocked,
    url="https://shop.example.com/item",
    request=SimpleNamespace(url="https://shop.example.com/item"),
    history=[],
)
print(check_response(resp))  # BLOCK blocked (0.95): HTTP 403

# 4. Then, in a terminal:  bouncer report bouncer.jsonl
