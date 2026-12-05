"""Helpers to turn raw HTML or markdown into the visible text a reader would see."""

from __future__ import annotations

import re
from html.parser import HTMLParser
from typing import ClassVar

_TAG_RE = re.compile(r"<\s*(html|body|div|head|script|meta|p|span)\b", re.I)
_TITLE_RE = re.compile(r"<title>[^<]*</title>", re.I)
_MD_NOISE_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)|\[([^\]]*)\]\([^)]*\)|[#*_>`|-]{1,}")


def looks_like_html(raw: str) -> bool:
    return len(_TAG_RE.findall(raw[:20000])) >= 2


_HIDDEN_STYLE_RE = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden", re.I)
_VOID = {
    "area",
    "base",
    "br",
    "col",
    "embed",
    "hr",
    "img",
    "input",
    "link",
    "meta",
    "source",
    "track",
    "wbr",
}


class _Visible(HTMLParser):
    _SKIP: ClassVar[set[str]] = {"script", "style", "noscript", "template", "svg", "head"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.scripts = 0
        self._skip_depth = 0
        # Elements hidden with display:none / visibility:hidden / the hidden
        # attribute. Anti-bot pages park obfuscated challenge code in these.
        self._hidden_stack: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "script":
            self.scripts += 1
        if tag in _VOID:
            return
        if tag in self._SKIP:
            self._skip_depth += 1
        a = dict(attrs)
        if self._hidden_stack or "hidden" in a or _HIDDEN_STYLE_RE.search(a.get("style") or ""):
            self._hidden_stack.append(tag)

    def handle_endtag(self, tag):
        if tag in self._SKIP and self._skip_depth:
            self._skip_depth -= 1
        # pop back to the matching open tag; tolerate sloppy nesting
        if self._hidden_stack and tag in self._hidden_stack:
            while self._hidden_stack and self._hidden_stack.pop() != tag:
                pass

    def handle_data(self, data):
        if not self._skip_depth and not self._hidden_stack:
            self.parts.append(data)


def visible_text(raw: str) -> tuple[str, int]:
    """Return (visible_text, script_tag_count). Works on HTML, markdown or plain text."""
    if not raw:
        return "", 0
    if looks_like_html(raw):
        p = _Visible()
        try:
            p.feed(raw)
            p.close()
        except Exception:  # malformed HTML should never crash a check
            pass
        text = " ".join(p.parts)
        scripts = p.scripts
    else:
        # markdown: keep link text, drop link targets, images and formatting marks.
        # A <title> an adapter put back is metadata, not page text, so it does
        # not count toward length (a title-only page is still empty).
        text = _MD_NOISE_RE.sub(lambda m: m.group(1) or " ", _TITLE_RE.sub(" ", raw))
        scripts = 0
    return re.sub(r"\s+", " ", text).strip(), scripts
