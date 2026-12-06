"""Sent to a sign-in page instead of the page that was asked for."""

from __future__ import annotations

import re
from urllib.parse import urlparse

from ..verdict import Finding
from . import Response

# Whole path words only: /login, /Account/Login, /v3/signin, /logon/LogonPoint, /login-wall,
# but not /designing or /blogging. Case matters so camelCase (LogonPoint) still splits.
_LOGIN_PATH = re.compile(
    r"(?<![a-z])(?i:log-?in|log-?on|sign-?in|sign_in|iniciar[-_]sesi[oó]n|anmelden|connexion"
    r"|dang-?nhap|giris|logowanie)(?![a-z])"
)
_LOGIN_HOSTS = ("login.microsoftonline.com", "login.live.com")
_LOGIN_HOST_PREFIX = ("login.", "signin.", "sso.", "auth.")
# Sign-in screens are short; a long page that merely went through a login URL is real content.
MAX_LEN = 2000


def _is_login(url: str | None) -> bool:
    if not url:
        return False
    u = urlparse(url)
    host = (u.hostname or "").lower()
    return (
        host in _LOGIN_HOSTS
        or host.startswith(_LOGIN_HOST_PREFIX)
        or bool(_LOGIN_PATH.search(u.path))
        or bool(_LOGIN_PATH.search(u.fragment))
    )


def detect(r: Response) -> Finding | None:
    if not r.final_url or r.final_url == r.url or r.visible_len > MAX_LEN:
        return None
    if _is_login(r.url) or not _is_login(r.final_url):
        return None
    path = urlparse(r.final_url).path or "/"
    return Finding(
        "login_wall", f"redirected to a sign-in page ({path[:60]})", 0.85, "login/redirect"
    )
