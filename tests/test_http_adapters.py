"""httpx and requests adapters. Local transports only; no network."""

from __future__ import annotations

import ast
import asyncio
import json
import socket
import threading
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlparse

import httpx
import pytest
import requests
from requests.adapters import BaseAdapter

import bouncer
from bouncer.adapters.httpx import check_response as check_httpx
from bouncer.adapters.requests import check_response as check_requests

LOGIN = "<html><title>Sign in</title><body><p>Please sign in to continue</p></body></html>"
ARTICLE = "A real article about river otters and how they hunt in the current. " * 8
ROOT = Path(__file__).resolve().parents[1]


def _route(host: str, path: str) -> tuple[int, list[tuple[str, str]], bytes]:
    if host == "news.example" and path == "/article/1":
        return 302, [("Location", "https://accounts.login.test/sign-in")], b""
    if host == "news.example" and path == "/chain":
        return 302, [("Location", "https://mid.example/hop")], b""
    if host == "mid.example":
        return 302, [("Location", "https://accounts.login.test/sign-in")], b""
    if host == "accounts.login.test":
        return 200, [("Content-Type", "text/html")], LOGIN.encode()
    if path == "/denied":
        return 403, [("X-Block", "1")], ARTICLE.encode()
    if path == "/slow":
        return 429, [("Retry-After", "30")], ARTICLE.encode()
    if path == "/challenge":
        return 200, [("CF-Mitigated", "challenge")], ARTICLE.encode()
    return 200, [("Content-Type", "text/plain")], ARTICLE.encode()


def _httpx_handler(request: httpx.Request) -> httpx.Response:
    status, headers, body = _route(request.url.host, request.url.path)
    return httpx.Response(status, headers=headers, content=body)


class _LocalAdapter(BaseAdapter):
    """answers every http(s) request from _route. Never opens a socket."""

    def send(self, request, **_kwargs):
        parsed = urlparse(request.url)
        status, headers, body = _route(parsed.hostname or "", parsed.path)
        response = requests.Response()
        response.status_code = status
        response.url = request.url
        response.request = request
        response.encoding = "utf-8"
        response.reason = "OK"
        for key, value in headers:
            response.headers[key] = value
        response.raw = BytesIO(body)
        return response

    def close(self) -> None:
        return None


def _fetch(kind: str, url: str, *, follow: bool = True):
    if kind == "httpx":
        with httpx.Client(
            transport=httpx.MockTransport(_httpx_handler),
            follow_redirects=follow,
            trust_env=False,
        ) as client:
            return client.get(url)
    session = requests.Session()
    session.trust_env = False
    adapter = _LocalAdapter()
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    try:
        return session.get(url, allow_redirects=follow)
    finally:
        session.close()


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    # On Windows, socket.socketpair() is emulated with a loopback connect, and
    # the asyncio ProactorEventLoop uses it for its self-pipe. Let connect()
    # through only while socketpair() is running; everything else is blocked.
    real_connect = socket.socket.connect
    real_socketpair = socket.socketpair
    in_socketpair = threading.local()

    def boom(*args, **kwargs):
        del args, kwargs
        raise AssertionError("test tried to use the network")

    def guarded_connect(self, address):
        if getattr(in_socketpair, "active", False):
            return real_connect(self, address)
        return boom()

    def guarded_socketpair(*args, **kwargs):
        in_socketpair.active = True
        try:
            return real_socketpair(*args, **kwargs)
        finally:
            in_socketpair.active = False

    monkeypatch.setattr(socket, "create_connection", boom)
    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket, "socketpair", guarded_socketpair)
    # The Windows proactor connects through IOCP ConnectEx, not socket.connect.
    proactor = getattr(asyncio, "IocpProactor", None)
    if proactor is not None:
        monkeypatch.setattr(proactor, "connect", boom)


def _check(kind: str):
    return check_httpx if kind == "httpx" else check_requests


@pytest.mark.parametrize("kind", ["httpx", "requests"])
def test_redirect_to_login(kind):
    response = _fetch(kind, "https://news.example/article/1")
    verdict = _check(kind)(response)
    assert verdict.category == "login_wall"
    assert verdict.rule_id == "generic/login-wall"
    assert not verdict.ok
    off_site = next(f for f in verdict.findings if f.rule_id == "redirect/off-site")
    assert off_site.reason == "asked for news.example but landed on login.test"


@pytest.mark.parametrize("kind", ["httpx", "requests"])
def test_redirect_chain_keeps_the_url_that_was_asked_for(kind):
    verdict = _check(kind)(_fetch(kind, "https://news.example/chain"))
    off_site = next(f for f in verdict.findings if f.rule_id == "redirect/off-site")
    assert off_site.reason == "asked for news.example but landed on login.test"
    assert verdict.category == "login_wall"


def test_httpx_async_redirect_to_login():
    async def run():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(_httpx_handler),
            follow_redirects=True,
            trust_env=False,
        ) as client:
            return await client.get("https://news.example/article/1")

    response = asyncio.run(run())
    assert type(response) is httpx.Response
    verdict = check_httpx(response)
    assert verdict.category == "login_wall"
    off_site = next(f for f in verdict.findings if f.rule_id == "redirect/off-site")
    assert off_site.reason == "asked for news.example but landed on login.test"


@pytest.mark.parametrize("kind", ["httpx", "requests"])
def test_status_403_and_429(kind):
    denied = _check(kind)(_fetch(kind, "https://shop.example/denied"))
    limited = _check(kind)(_fetch(kind, "https://shop.example/slow"))
    assert denied.category == "blocked" and denied.rule_id == "status/403"
    assert not denied.ok
    assert limited.category == "rate_limited" and limited.rule_id == "status/429"
    assert not limited.ok


@pytest.mark.parametrize("kind", ["httpx", "requests"])
def test_challenge_header_blocks_a_long_page(kind):
    verdict = _check(kind)(_fetch(kind, "https://shop.example/challenge"))
    assert verdict.category == "blocked"
    assert verdict.rule_id == "status/cf-mitigated"


@pytest.mark.parametrize("kind", ["httpx", "requests"])
def test_clean_page_passes(kind):
    verdict = _check(kind)(_fetch(kind, "https://shop.example/article"))
    assert verdict.ok and not verdict.flagged


@pytest.mark.parametrize("kind", ["httpx", "requests"])
def test_unfollowed_redirect_is_not_treated_as_off_site(kind):
    verdict = _check(kind)(_fetch(kind, "https://news.example/article/1", follow=False))
    assert verdict.category == "empty"
    assert all(f.rule_id != "redirect/off-site" for f in verdict.findings)


def test_httpx_unread_stream_tells_you_to_read():
    response = httpx.Response(200, stream=iter([b"hello"]))
    with pytest.raises(RuntimeError, match="has not been read"):
        check_httpx(response)


def test_bytes_body_is_decoded_when_text_is_absent():
    response = SimpleNamespace(
        status_code=403,
        content=ARTICLE.encode(),
        url="https://shop.example/denied",
        headers={},
        history=[],
    )
    assert check_httpx(response).rule_id == "status/403"


def test_httpx_response_without_request_still_uses_status():
    response = httpx.Response(429, text=ARTICLE, headers={"Retry-After": "5"})
    verdict = check_httpx(response)
    assert verdict.category == "rate_limited"
    assert verdict.rule_id == "status/429"


def test_duck_typed_response_carries_redirect_and_status():
    hop = SimpleNamespace(
        status_code=302,
        url="https://news.example/article/1",
        request=SimpleNamespace(url="https://news.example/article/1"),
        headers={},
        text="",
        history=[],
    )
    response = SimpleNamespace(
        status_code=200,
        url="https://accounts.login.test/sign-in",
        request=SimpleNamespace(url="https://accounts.login.test/sign-in"),
        headers={"CF-Mitigated": "challenge"},
        text=LOGIN,
        history=[hop],
    )
    verdict = check_requests(response)
    # The challenge header outranks the login wall, which proves headers arrived.
    assert verdict.rule_id == "status/cf-mitigated"
    off_site = next(f for f in verdict.findings if f.rule_id == "redirect/off-site")
    assert off_site.reason == "asked for news.example but landed on login.test"


def test_keyword_arguments_override_extracted_values():
    response = _fetch("httpx", "https://shop.example/denied")
    warned = check_httpx(response, mode="warn")
    assert warned.ok and warned.flagged and warned.category == "blocked"
    # A caller-supplied status replaces the one on the response.
    ignored = check_httpx(response, status_code=200)
    assert ignored.ok and not ignored.flagged


def test_source_defaults(tmp_path):
    log = tmp_path / "log.jsonl"
    bouncer.configure(str(log))
    try:
        check_httpx(_fetch("httpx", "https://shop.example/article"))
        check_requests(_fetch("requests", "https://shop.example/article"))
    finally:
        bouncer.configure(None)
    rows = [json.loads(line) for line in log.read_text().splitlines()]
    assert [row["source"] for row in rows] == ["httpx", "requests"]


@pytest.mark.parametrize("bad", [None, "page", b"page", {"status_code": 403}, ["nope"]])
def test_rejects_non_responses(bad):
    with pytest.raises(TypeError):
        check_httpx(bad)


def test_adapters_do_not_import_the_clients():
    for name in ("httpx.py", "requests.py", "_http.py"):
        tree = ast.parse((ROOT / "src" / "bouncer" / "adapters" / name).read_text())
        modules: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.add(node.module.split(".")[0])
        assert "httpx" not in modules
        assert "requests" not in modules
