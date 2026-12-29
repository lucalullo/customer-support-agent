"""Explicit OAuth transport for an isolated Gmail test process.

Never imported from the API, worker or local delivery ledger. Callers must
obtain a user-delegated access token separately. No persistent token cache.
"""

import json
import time
from http.client import HTTPException, HTTPSConnection
from typing import Any
from urllib.parse import urlsplit

from support.gmail import Gmail, HttpResult, Mailbox, OAuthGrant, Unavailable, base


def google_request(
    method: str, url: str, *, headers: dict[str, str], body: bytes | None, timeout: float
) -> HttpResult:
    target = urlsplit(url)
    if (
        target.scheme != "https"
        or target.netloc != "gmail.googleapis.com"
        or not url.startswith(base + "/")
        or target.fragment
        or method not in {"GET", "POST"}
        or (method == "POST" and url != base + "/messages/send")
    ):
        raise Unavailable("invalid_destination")
    connection = HTTPSConnection("gmail.googleapis.com", timeout=min(timeout, 5.0))
    try:
        # A fresh connection per request, no redirect and no automatic replay.
        path = target.path + ("?" + target.query if target.query else "")
        connection.request(method, path, body=body, headers=headers)
        response = connection.getresponse()
        raw = response.read(131073)
        if len(raw) > 131072:
            raise OSError("Oversize Gmail response")
        parsed: Any = json.loads(raw)
        if not isinstance(parsed, dict):
            raise OSError("Invalid Gmail response")
        return HttpResult(response.status, parsed)
    except (HTTPException, OSError, ValueError):
        raise OSError("Gmail request interrupted") from None
    finally:
        connection.close()


def dedicated_test_client(config: Mailbox, grant: OAuthGrant) -> Gmail:
    if (
        not config.enabled
        or not config.test_verified
        or any(v.endswith(".invalid") for v in (config.account, config.correspondent))
    ):
        raise Unavailable("disabled")
    return Gmail(config, lambda: grant, google_request, time.time)
