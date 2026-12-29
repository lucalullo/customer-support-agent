"""Gmail REST protocol for a dedicated OAuth test mailbox.

This module has no environment reader, browser flow, default token or background
poller. The demo has no network transport. The integration harness injects an
exchange at the HTTP boundary and uses synthetic messages exclusively.
"""

import base64
import binascii
import hashlib
import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import formatdate
from typing import Any, Literal, Protocol
from urllib.parse import urlencode

base = "https://gmail.googleapis.com/gmail/v1/users/me"
scopes = frozenset(
    {"https://www.googleapis.com/auth/gmail.readonly", "https://www.googleapis.com/auth/gmail.send"}
)
read_scopes = frozenset({"https://www.googleapis.com/auth/gmail.readonly"})
message_id = re.compile(r"<[A-Za-z0-9._+%-]{1,100}@[a-zA-Z0-9.-]{1,128}>")
resource_id = re.compile(r"[A-Za-z0-9_-]{1,120}")
address = re.compile(r"[a-z0-9._+-]{1,64}@[a-z0-9.-]{1,128}")
Json = dict[str, Any]


class Unavailable(Exception):
    """Only non-sensitive outcome codes cross this boundary."""


@dataclass(frozen=True)
class OAuthGrant:
    access_token: str = field(repr=False)
    granted: frozenset[str]
    expires_at: float


@dataclass(frozen=True)
class HttpResult:
    status: int
    payload: Json = field(repr=False)


class Request(Protocol):
    def __call__(
        self, method: str, url: str, *, headers: dict[str, str], body: bytes | None, timeout: float
    ) -> HttpResult: ...


@dataclass(frozen=True)
class Mailbox:
    account: str
    correspondent: str
    enabled: bool = False
    test_verified: bool = False

    def __post_init__(self) -> None:
        if self.account == self.correspondent or any(
            not address.fullmatch(v) for v in (self.account, self.correspondent)
        ):
            raise ValueError("Invalid trial binding")


@dataclass(frozen=True)
class Incoming:
    provider_id: str
    thread: str
    external: str
    sender: str
    subject: str
    raw: bytes = field(repr=False)


@dataclass(frozen=True)
class ApprovedReply:
    intent: int
    ticket_revision: int
    draft_revision: int
    approved_by: int
    to: str
    content: str = field(repr=False)
    subject: str
    reference: str
    thread: str

    def reference_id(self, account: str) -> str:
        identity = json.dumps(
            [
                account,
                self.intent,
                self.ticket_revision,
                self.draft_revision,
                self.approved_by,
                self.to,
                self.content,
                self.subject,
                self.reference,
                self.thread,
            ],
            separators=(",", ":"),
        ).encode()
        key = hashlib.sha256(identity).hexdigest()
        return f"<support.{key}@{account.split('@')[1]}>"


@dataclass(frozen=True)
class Receipt:
    state: Literal["SENT", "UNKNOWN", "FAILED"]
    provider_id: str | None = None


def encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def decode(raw: object) -> bytes:
    if not isinstance(raw, str) or len(raw) > 87384:
        raise Unavailable("invalid_size")
    try:
        binary = base64.b64decode(raw + "=" * (-len(raw) % 4), altchars=b"-_", validate=True)
    except (ValueError, binascii.Error):
        raise Unavailable("invalid_encoding") from None
    if not 0 < len(binary) <= 65536:
        raise Unavailable("invalid_size")
    return binary


class Gmail:
    """One explicitly selected message at a time. No listing of an entire inbox."""

    def __init__(
        self,
        config: Mailbox,
        grant: Callable[[], OAuthGrant],
        request: Request,
        now: Callable[[], float],
    ) -> None:
        self.config = config
        self.grant = grant
        self.request = request
        self.now = now

    def _invoke(self, path: str, body: Json | None = None) -> HttpResult:
        if not (self.config.enabled and self.config.test_verified):
            raise Unavailable("disabled")
        grant = self.grant()
        if (
            (grant.granted != scopes and (body is not None or grant.granted != read_scopes))
            or grant.expires_at <= self.now() + 30
            or not grant.access_token.strip()
        ):
            raise Unavailable("oauth_required")
        headers = {
            "Authorization": "Bearer " + grant.access_token,
            "Content-Type": "application/json",
        }
        return self.request(
            "GET" if body is None else "POST",
            base + path,
            headers=headers,
            body=json.dumps(body).encode() if body is not None else None,
            timeout=5.0,
        )

    def verify_account(self) -> None:
        result = self._invoke("/profile")
        if result.status != 200 or result.payload.get("emailAddress") != self.config.account:
            raise Unavailable("wrong_account")

    def get_selected(self, key: str) -> Incoming:
        if not resource_id.fullmatch(key):
            raise Unavailable("invalid_reference")
        self.verify_account()
        result = self._invoke(f"/messages/{key}?format=raw")
        payload = result.payload
        thread = payload.get("threadId", "")
        if (
            result.status != 200
            or payload.get("id") != key
            or "INBOX" not in payload.get("labelIds", [])
            or not isinstance(thread, str)
            or not resource_id.fullmatch(thread)
            or payload.get("sizeEstimate", 0) > 65536
        ):
            raise Unavailable("unsupported_message")
        raw = decode(payload.get("raw"))
        msg = BytesParser(policy=policy.default.clone(raise_on_defect=True)).parsebytes(raw)
        if not isinstance(msg, EmailMessage) or any(
            len(msg.get_all(h, [])) != 1 for h in ("From", "To", "Message-ID", "Subject")
        ):
            raise Unavailable("invalid_headers")
        if (
            not message_id.fullmatch(str(msg["Message-ID"]))
            or any(msg[key] for key in ("Cc", "Bcc", "Resent-To", "Resent-From"))
            or len(msg.get_all("Reply-To", [])) > 1
            or (msg["Reply-To"] and str(msg["Reply-To"]) != self.config.correspondent)
            or not str(msg["Subject"]).strip()
            or len(str(msg["Subject"])) > 200
            or any(c in str(msg["Subject"]) for c in ("\r", "\n", "\0"))
            or str(msg["To"]) != self.config.account
            or str(msg["From"]) != self.config.correspondent
        ):
            raise Unavailable("unexpected_envelope")
        if (
            msg.get_content_type() != "text/plain"
            or msg.get_content_disposition() == "attachment"
            or msg.get_filename()
        ):
            raise Unavailable("unsupported_content")
        content = msg.get_content()
        if (
            not isinstance(content, str)
            or not 1 <= len(content.strip()) <= 20000
            or "\x00" in content
            or "\ufffd" in content
        ):
            raise Unavailable("invalid_content")
        return Incoming(
            key, thread, str(msg["Message-ID"]), self.config.correspondent, str(msg["Subject"]), raw
        )

    def submit_once(self, reply: ApprovedReply) -> Receipt:
        if not self.config.enabled or not self.config.test_verified:
            raise Unavailable("disabled")
        if (
            not resource_id.fullmatch(reply.thread)
            or not message_id.fullmatch(reply.reference)
            or not reply.subject.strip()
            or len(reply.subject) > 200
            or reply.to != self.config.correspondent
            or min(reply.intent, reply.draft_revision, reply.ticket_revision, reply.approved_by) < 1
            or not 1 <= len(reply.content) <= 4000
            or not reply.content.strip()
            or any(s in reply.subject for s in ("\r", "\n", "\0"))
            or "\0" in reply.content
            or "\r" in reply.content
        ):
            raise Unavailable("invalid_approved_artifact")
        self.verify_account()
        msg = EmailMessage(policy=policy.SMTP)
        msg["From"] = self.config.account
        msg["To"] = reply.to
        msg["Subject"] = reply.subject
        msg["Message-ID"] = reply.reference_id(self.config.account)
        msg["In-Reply-To"] = reply.reference
        msg["References"] = reply.reference
        msg["Date"] = formatdate(self.now(), usegmt=True)
        msg.set_content(reply.content, charset="utf-8", cte="base64")
        # set_content normally adds a final newline. Preserve the approved text exactly.
        msg.set_payload(base64.encodebytes(reply.content.encode("utf-8")).decode("ascii"))
        payload = {"raw": encode(msg.as_bytes()), "threadId": reply.thread}
        try:
            result = self._invoke("/messages/send", payload)
        except (OSError, ValueError, TypeError):
            return Receipt("UNKNOWN")
        if result.status in (400, 401, 403, 404, 413, 429):
            return Receipt("FAILED")
        provider_id = result.payload.get("id")
        if (
            result.status != 200
            or not isinstance(provider_id, str)
            or not resource_id.fullmatch(provider_id)
            or result.payload.get("threadId") != reply.thread
        ):
            return Receipt("UNKNOWN")
        return Receipt("SENT", provider_id)

    def reconcile(self, reply: ApprovedReply) -> Receipt:
        self.verify_account()
        ref = reply.reference_id(self.config.account)
        query = urlencode({"q": "in:sent rfc822msgid:" + ref[1:-1], "maxResults": 2})
        response = self._invoke("/messages?" + query)
        hits = response.payload.get("messages", [])
        if (
            response.status != 200
            or not isinstance(hits, list)
            or len(hits) != 1
            or not isinstance(hits[0], dict)
            or response.payload.get("nextPageToken")
        ):
            return Receipt("UNKNOWN")
        key = hits[0].get("id", "")
        if not isinstance(key, str) or not resource_id.fullmatch(key):
            return Receipt("UNKNOWN")
        result = self._invoke(f"/messages/{key}?format=raw")
        if (
            result.status != 200
            or result.payload.get("threadId") != reply.thread
            or "SENT" not in result.payload.get("labelIds", [])
        ):
            return Receipt("UNKNOWN")
        mail = BytesParser(policy=policy.default).parsebytes(decode(result.payload.get("raw")))
        if (
            all(
                len(mail.get_all(h, [])) == 1
                for h in ("Message-ID", "From", "To", "Subject", "In-Reply-To")
            )
            and not any(mail[h] for h in ("Bcc", "Cc"))
            and str(mail["In-Reply-To"]) == reply.reference
            and str(mail["Message-ID"]) == ref
            and str(mail["To"]) == reply.to
            and str(mail["From"]) == self.config.account
            and str(mail["Subject"]) == reply.subject
            and mail.get_content_type() == "text/plain"
            and mail.get_payload(decode=True) == reply.content.encode("utf-8")
        ):
            return Receipt("SENT", key)
        return Receipt("UNKNOWN")
