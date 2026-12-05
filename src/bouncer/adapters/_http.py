"""Read the fields ``check()`` wants off an HTTP response.

httpx and requests are not imported. Any object with the same attributes works
(status_code, headers, text or content, url, request, history). Sync and async
httpx share one response type, so both go through here.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from ..core import check
from ..verdict import Verdict

# httpx raises these (they subclass RuntimeError) when the body was streamed
# and is not sitting on the response. Matched by class name so this module
# does not import the client.
_UNREAD = {"ResponseNotRead", "RequestNotRead"}
_CONSUMED = {"StreamConsumed", "StreamClosed"}
_FIELDS = ("status_code", "text", "content", "url", "headers", "history", "request")


def check_http_response(response: Any, **kwargs: Any) -> Verdict:
    """Check a duck-typed HTTP response.

    Keyword arguments are passed through to ``bouncer.check`` and win over the
    values read from the response (``url``, ``final_url``, ``status_code``,
    ``headers``, ``mode``, ``source``, ...).
    """
    if not _looks_like_response(response):
        got = "None" if response is None else type(response).__name__
        raise TypeError(f"check_response() expected an HTTP response, got {got}")

    content = _body(response)
    url, final_url = _urls(response)
    status_code = _status_code(response)
    headers = _headers(response)
    if url is not None:
        kwargs.setdefault("url", url)
    if final_url is not None:
        kwargs.setdefault("final_url", final_url)
    if status_code is not None:
        kwargs.setdefault("status_code", status_code)
    if headers:
        kwargs.setdefault("headers", headers)
    return check(content, **kwargs)


def _looks_like_response(response: Any) -> bool:
    if response is None or isinstance(response, (str, bytes, bytearray, Mapping, Sequence)):
        return False
    fields = getattr(response, "__dict__", None)
    declared = type(response)
    for name in _FIELDS:
        if hasattr(declared, name):
            return True
        if isinstance(fields, dict) and name in fields:
            return True
    return False


def _attr(obj: Any, name: str) -> Any:
    """getattr that turns missing data into None.

    An httpx response built without a request raises RuntimeError from ``.url``
    and ``.request``. A streaming response raises ResponseNotRead from ``.text``
    until the caller reads it. Anything else propagates.
    """
    try:
        return getattr(obj, name)
    except AttributeError:
        return None
    except Exception as exc:
        unread = _body_error(exc)
        if unread is not None:
            raise unread from exc
        if isinstance(exc, RuntimeError) and "request instance has not been set" in str(exc):
            return None
        raise


def _body_error(exc: BaseException) -> RuntimeError | None:
    name = type(exc).__name__
    message = str(exc)
    if name in _UNREAD or "without having called `read()`" in message:
        return RuntimeError(
            "response body has not been read. Call read() or await aread() before check_response()"
        )
    if name in _CONSUMED or "already been streamed" in message:
        return RuntimeError(
            "response body was already streamed. Read it with read() or aread() "
            "before check_response()"
        )
    return None


def _body(response: Any) -> str:
    text = _attr(response, "text")
    if isinstance(text, str):
        return text
    raw = _attr(response, "content")
    if isinstance(raw, str):
        return raw
    if isinstance(raw, (bytes, bytearray)):
        encoding = _attr(response, "encoding")
        if not isinstance(encoding, str) or not encoding:
            encoding = "utf-8"
        try:
            return bytes(raw).decode(encoding, errors="replace")
        except LookupError:
            return bytes(raw).decode("utf-8", errors="replace")
    return ""


def _status_code(response: Any) -> int | None:
    code = _attr(response, "status_code")
    if isinstance(code, bool) or not isinstance(code, int):
        return None
    return code


def _headers(response: Any) -> dict[str, str] | None:
    raw = _attr(response, "headers")
    if isinstance(raw, (str, bytes)) or not raw:
        return None
    try:
        pairs = raw.items() if isinstance(raw, Mapping) else list(raw)
    except TypeError:
        return None
    parsed: dict[str, str] = {}
    for item in pairs:
        if not isinstance(item, tuple) or len(item) != 2:
            continue
        key, value = item
        if key is None:
            continue
        parsed[str(key)] = "" if value is None else str(value)
    return parsed or None


def _url_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _request_url(obj: Any) -> str | None:
    request = _attr(obj, "request")
    if request is None:
        return None
    if isinstance(request, Mapping):
        return _url_str(request.get("url"))
    return _url_str(_attr(request, "url"))


def _hop_url(obj: Any) -> str | None:
    """URL this hop was fetched from.

    requests stores it on ``response.url``. httpx's ``response.url`` is the
    request URL (and raises when no request was attached), so the request is
    the other place to look.
    """
    direct = _url_str(_attr(obj, "url"))
    if direct:
        return direct
    return _request_url(obj)


def _history(response: Any) -> list[Any]:
    raw = _attr(response, "history")
    if not raw:
        return []
    try:
        return [hop for hop in raw if hop is not response]
    except TypeError:
        return []


def _urls(response: Any) -> tuple[str | None, str | None]:
    """Return ``(requested_url, final_url)``.

    After a redirect, both libraries point ``response.request`` at the last hop.
    The URL the caller asked for is the first history entry. ``final_url`` is
    omitted when it is the same string as the requested URL, so a response that
    never redirected does not look like one.
    """
    final = _hop_url(response)
    asked = final
    for hop in _history(response):
        found = _hop_url(hop)
        if found:
            asked = found
            break
    if asked is None:
        return None, None
    if final is None or final == asked:
        return asked, None
    return asked, final
