"""bouncer.check(): decide whether a fetched response is worth sending to an LLM."""

from __future__ import annotations

import functools
from collections.abc import Mapping, Sequence

from . import log as _log
from .detectors import Response, emptiness, login, redirect, shell, status
from .rules import Rule, load_rules
from .rules import detect as detect_rules
from .verdict import Finding, Verdict

MODES = ("block", "warn")


@functools.lru_cache(maxsize=1)
def _default_rules() -> tuple:
    return tuple(load_rules())


def check(
    content: str | None,
    *,
    url: str | None = None,
    status_code: int | None = None,
    final_url: str | None = None,
    headers: Mapping[str, str] | None = None,
    mode: str = "block",
    min_length: int = 50,
    threshold: float = 0.7,
    rules: Sequence[Rule] | None = None,
    source: str | None = None,
) -> Verdict:
    """Check one response.

    content     -- the HTML, markdown or text you got back.
    url         -- the URL you asked for (enables site-specific rules).
    final_url   -- the URL you ended up on after redirects, if you know it.
    status_code -- HTTP status, if you have it.
    headers     -- response headers, if you have them.
    mode        -- "block": flagged responses get ok=False.
                   "warn":  ok stays True; use .flagged to see problems.
    min_length  -- visible characters below which a response counts as empty.
    threshold   -- findings below this confidence are reported but never block.
    rules       -- custom rule list (default: built-in rules).
    source      -- label for logs, e.g. "firecrawl" or "tavily".
    """
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")

    r = Response(content or "", url, status_code, headers or {}, final_url)

    # Detectors run from most specific to most generic. A named rule ("DataDome
    # captcha") explains a page better than "empty", so the first confident
    # finding in this order becomes the verdict's category.
    findings: list[Finding] = []
    hit = status.detect(r)
    if hit:
        findings.append(hit)
    findings.extend(detect_rules(r, _default_rules() if rules is None else rules))
    for det in (
        lambda: login.detect(r),
        lambda: redirect.detect(r),
        lambda: shell.detect(r),
        lambda: emptiness.detect(r, min_length),
    ):
        hit = det()
        if hit:
            findings.append(hit)

    if not findings:
        v = Verdict(ok=True)
    else:
        confident = [f for f in findings if f.confidence >= threshold]
        top = confident[0] if confident else max(findings, key=lambda f: f.confidence)
        blocking = mode == "block" and top.confidence >= threshold
        v = Verdict(
            ok=not blocking,
            flagged=True,
            category=top.category,
            reason=top.reason,
            confidence=top.confidence,
            rule_id=top.rule_id,
            findings=tuple(findings),
        )
    _log.record(v, url=url, source=source, chars=r.visible_len, raw_chars=len(r.raw))
    return v
