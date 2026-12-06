"""Loading and matching YAML rules.

A rule file looks like this:

    id: generic/cloudflare-challenge
    category: blocked
    description: Cloudflare "checking your browser" interstitial
    confidence: 0.95
    max_length: 1500          # optional: only match if visible text is this short
    unbounded: false          # optional: true raises the cap to UNBOUNDED_MAX
    skip_scripts: false       # optional: true also ignores <script> bodies
    url_contains: [example.com]   # optional: only for these sites
    match:
      any:                    # at least one must match
        - contains: "just a moment..."
        - regex: "attention required! \\| cloudflare"
      all:                    # optional: every one must match
        - contains: "cloudflare"

Matching is case-insensitive and runs on the raw response (HTML or markdown).
A capped rule (not unbounded) skips <style> bodies, which never show text.
Set skip_scripts on a phrase rule whose words also turn up in script bodies
(translation bundles, library error messages) on ordinary pages. Unbounded
rules always read the whole response: vendors put challenge markers in scripts.
Set unbounded only for a marker ordinary page text does not contain. An
unbounded rule must not also set max_length. It still stops at UNBOUNDED_MAX
visible characters: a long real page can carry a vendor's overlay markup at
the end (allegro.pl served full listings plus a DataDome iframe), and a real
challenge page is never that long.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

import yaml

from .detectors import Response
from .verdict import CATEGORIES, Finding

UNBOUNDED_MAX = 15000
BUILTIN_DIR = Path(__file__).parent / "rules"


class RuleError(ValueError):
    pass


@dataclass(frozen=True)
class _Cond:
    contains: str | None = None
    regex: re.Pattern | None = None

    def test(self, haystack: str) -> bool:
        if self.contains is not None:
            return self.contains in haystack
        # parse_rule always sets exactly one of contains or regex.
        assert self.regex is not None
        return bool(self.regex.search(haystack))


@dataclass(frozen=True)
class Rule:
    id: str
    category: str
    description: str
    confidence: float
    any: Sequence[_Cond]
    all: Sequence[_Cond]
    max_length: int | None
    unbounded: bool
    url_contains: Sequence[str]
    source: str
    skip_scripts: bool = False

    @property
    def site_specific(self) -> bool:
        return bool(self.url_contains)

    def match(self, r: Response) -> Finding | None:
        if self.url_contains and not any(u in r.url_lower for u in self.url_contains):
            return None
        cap = UNBOUNDED_MAX if self.unbounded else self.max_length
        if cap is not None and r.visible_len > cap:
            return None
        if self.unbounded:
            hay = r.raw_lower
        elif self.skip_scripts:
            hay = r.no_script_lower
        else:
            hay = r.no_style_lower
        if self.any and not any(c.test(hay) for c in self.any):
            return None
        if self.all and not all(c.test(hay) for c in self.all):
            return None
        return Finding(self.category, self.description, self.confidence, self.id)


def _cond(item, where: str) -> _Cond:
    if not isinstance(item, dict) or len(item) != 1:
        raise RuleError(f"{where}: each condition must be {{contains: ...}} or {{regex: ...}}")
    ((kind, value),) = item.items()
    if not isinstance(value, str) or not value:
        raise RuleError(f"{where}: {kind} needs a non-empty string")
    if kind == "contains":
        return _Cond(contains=value.lower())
    if kind == "regex":
        try:
            return _Cond(regex=re.compile(value, re.I))
        except re.error as e:
            raise RuleError(f"{where}: bad regex {value!r}: {e}") from e
    raise RuleError(f"{where}: unknown condition {kind!r}")


def parse_rule(data: dict, source: str = "<inline>") -> Rule:
    if not isinstance(data, dict):
        raise RuleError(f"{source}: rule must be a mapping")
    for key in ("id", "category", "match"):
        if key not in data:
            raise RuleError(f"{source}: missing '{key}'")
    if data["category"] not in CATEGORIES:
        raise RuleError(f"{source}: unknown category {data['category']!r}; use one of {CATEGORIES}")
    match = data["match"] or {}
    any_ = [_cond(c, f"{source} match.any") for c in match.get("any", [])]
    all_ = [_cond(c, f"{source} match.all") for c in match.get("all", [])]
    if not any_ and not all_:
        raise RuleError(f"{source}: match needs 'any' or 'all'")
    conf = float(data.get("confidence", 0.9))
    if not 0 < conf <= 1:
        raise RuleError(f"{source}: confidence must be in (0, 1]")
    unbounded = data.get("unbounded", False)
    if not isinstance(unbounded, bool):
        raise RuleError(f"{source}: unbounded must be true or false")
    if unbounded and data.get("max_length") is not None:
        raise RuleError(f"{source}: an unbounded rule does not take max_length")
    skip_scripts = data.get("skip_scripts", False)
    if not isinstance(skip_scripts, bool):
        raise RuleError(f"{source}: skip_scripts must be true or false")
    if unbounded and skip_scripts:
        raise RuleError(f"{source}: an unbounded rule reads scripts; drop skip_scripts")
    urls = data.get("url_contains") or []
    if isinstance(urls, str):
        urls = [urls]
    return Rule(
        id=str(data["id"]),
        category=data["category"],
        description=str(data.get("description", data["id"])),
        confidence=conf,
        any=tuple(any_),
        all=tuple(all_),
        max_length=data.get("max_length"),
        unbounded=unbounded,
        url_contains=tuple(u.lower() for u in urls),
        skip_scripts=skip_scripts,
        source=source,
    )


def load_rules(paths: Iterable[str | Path] = ()) -> list[Rule]:
    """Load the built-in rules plus any extra files or folders you pass."""
    files: list[Path] = sorted(BUILTIN_DIR.rglob("*.yaml"))
    for p in paths:
        p = Path(p)
        files.extend(sorted(p.rglob("*.yaml")) if p.is_dir() else [p])
    rules, seen = [], set()
    for f in files:
        for doc in yaml.safe_load_all(f.read_text(encoding="utf-8")):
            if doc is None:
                continue
            rule = parse_rule(doc, str(f))
            if rule.id in seen:
                raise RuleError(f"{f}: duplicate rule id {rule.id!r}")
            seen.add(rule.id)
            rules.append(rule)
    # Site-specific rules are checked first; they know their site better.
    rules.sort(key=lambda r: (not r.site_specific, -r.confidence))
    return rules


def detect(r: Response, rules: Sequence[Rule]) -> list[Finding]:
    return [f for f in (rule.match(r) for rule in rules) if f]
