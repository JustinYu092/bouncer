"""Detectors. Each takes a Response and returns a Finding or None."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass

from ..text import visible_text

# Style bodies never show text. Script bodies hold code and UI strings (i18n
# bundles, library error messages) that the page may never show either.
_STYLE_RE = re.compile(r"<style\b[^>]*>.*?</style\s*>", re.S)
_SCRIPT_RE = re.compile(r"<script\b[^>]*>.*?</script\s*>", re.S)


@dataclass
class Response:
    """Everything a detector may look at. Built once per check() call."""

    raw: str
    url: str | None
    status_code: int | None
    headers: Mapping[str, str]
    final_url: str | None = None

    def __post_init__(self) -> None:
        self.raw = self.raw or ""
        self.raw_lower = self.raw.lower()
        self.no_style_lower = _STYLE_RE.sub(" ", self.raw_lower)
        self.no_script_lower = _SCRIPT_RE.sub(" ", self.no_style_lower)
        self.visible, self.script_count = visible_text(self.raw)
        self.visible_lower = self.visible.lower()
        self.visible_len = len(self.visible)
        # Site rules match the site the content actually came from.
        self.url_lower = (self.final_url or self.url or "").lower()
        self.headers = {str(k).lower(): str(v) for k, v in (self.headers or {}).items()}
