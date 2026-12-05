"""requests: check a ``Response``.

Pass the response you already fetched. requests follows redirects by default,
and the requested URL is the first hop in that chain.

    import requests
    from bouncer.adapters.requests import check_response

    v = check_response(requests.get(url))
"""

from __future__ import annotations

from typing import Any

from ..verdict import Verdict
from ._http import check_http_response


def check_response(response: Any, **kwargs: Any) -> Verdict:
    """Check a ``requests.Response``.

    Reads the body, status code, headers, the URL you asked for and the URL
    after redirects, then calls ``bouncer.check``. Keyword arguments are passed
    through and override those values (``mode``, ``source``, ``url``, ...).
    """
    kwargs.setdefault("source", "requests")
    return check_http_response(response, **kwargs)
