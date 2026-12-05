"""httpx: check a response from a sync or async client.

``httpx.Client`` and ``httpx.AsyncClient`` both return ``httpx.Response``, so
one function covers both. Pass the response you already fetched.

    import httpx
    from bouncer.adapters.httpx import check_response

    with httpx.Client(follow_redirects=True) as client:
        v = check_response(client.get(url))

    async with httpx.AsyncClient(follow_redirects=True) as client:
        v = check_response(await client.get(url))

Pass ``follow_redirects=True``. httpx otherwise stops on the first response,
so the check sees that hop (often an empty 302) and its URL.
"""

from __future__ import annotations

from typing import Any

from ..verdict import Verdict
from ._http import check_http_response


def check_response(response: Any, **kwargs: Any) -> Verdict:
    """Check an ``httpx.Response`` (sync or async; same type).

    Reads the body, status code, headers, the URL you asked for and the URL
    after redirects, then calls ``bouncer.check``. Keyword arguments are passed
    through and override those values (``mode``, ``source``, ``url``, ...).
    """
    kwargs.setdefault("source", "httpx")
    return check_http_response(response, **kwargs)
