"""REST boundary tests. No browser consent flow or Google request is used."""

import json
from dataclasses import replace
from email import policy
from email.parser import BytesParser
from urllib.parse import unquote_plus

import pytest
from fastapi.testclient import TestClient

from support.gmail import (
    ApprovedReply,
    Gmail,
    HttpResult,
    Mailbox,
    OAuthGrant,
    Unavailable,
    base,
    decode,
    encode,
    scopes,
)
from support.gmail_transport import dedicated_test_client, google_request
from tests.test_knowledge import publish
from tests.test_review import decide, save
from tests.test_tickets import path, staff

sender = "tester@demo.invalid"
desk = "help@demo.invalid"
fixture = Mailbox(desk, sender, enabled=True, test_verified=True)
token = OAuthGrant("synthetic-oauth-marker", scopes, 500.0)
reply = ApprovedReply(
    110,
    3,
    2,
    8,
    sender,
    "Grazie!\n\nÈ disponibile anche in città.",
    "Consegna",
    "<first@demo.invalid>",
    "thread1",
)


class Exchange:
    def __init__(self):
        self.sent = []
        self.status = 200
        self.fail = False
        self.address = desk
        self.raw = b"From: tester@demo.invalid\r\nTo: help@demo.invalid\r\nSubject: Consegna\r\nMessage-ID: <first@demo.invalid>\r\n\r\nTest"
        self.ids = []

    def __call__(self, method, url, *, headers, body, timeout):
        assert headers["Authorization"] == "Bearer synthetic-oauth-marker"
        assert timeout == 5 and url.startswith(base + "/")
        if url == base + "/profile":
            return HttpResult(200, {"emailAddress": self.address})
        if url == base + "/messages/send":
            assert method == "POST"
            self.sent.append(json.loads(body))
            if self.fail:
                raise TimeoutError
            return HttpResult(self.status, {"id": "sent1", "threadId": "thread1"})
        assert method == "GET"
        if url.startswith(base + "/messages?"):
            assert "rfc822msgid:" in unquote_plus(url)
            return HttpResult(200, {"messages": self.ids})
        if url == base + "/messages/sent1?format=raw":
            return HttpResult(200, {**self.sent[0], "labelIds": ["SENT"], "id": "sent1"})
        assert url == base + "/messages/test1?format=raw"
        return HttpResult(
            200,
            {"id": "test1", "threadId": "thread1", "raw": encode(self.raw), "labelIds": ["INBOX"]},
        )


def connect(exchange: Exchange, config: Mailbox = fixture, access: OAuthGrant = token) -> Gmail:
    return Gmail(config, lambda: access, exchange, lambda: 100)


def test_oauth_gates(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GMAIL_ACCESS_TOKEN", "unused")
    exchange = Exchange()
    for config in [
        Mailbox(desk, sender),
        replace(fixture, enabled=False),
        replace(fixture, test_verified=False),
    ]:
        with pytest.raises(Unavailable, match="disabled"):
            connect(exchange, config).submit_once(reply)
    with pytest.raises(Unavailable):
        dedicated_test_client(fixture, token)
    for grant in [
        replace(token, expires_at=80),
        replace(token, granted=scopes | {"extra"}),
        replace(token, granted=frozenset()),
    ]:
        with pytest.raises(Unavailable, match="oauth"):
            connect(exchange, access=grant).submit_once(reply)
    exchange.address = "other@demo.invalid"
    with pytest.raises(Unavailable, match="account"):
        connect(exchange).submit_once(reply)
    assert not exchange.sent and token.access_token not in repr(token)


def test_offline_intake_to_human_review(admin: TestClient) -> None:
    supervisor = staff(admin, "reviewer", "supervisor")
    publish(admin)
    exchange = Exchange()
    exchange.raw = exchange.raw.replace(b"Subject: Consegna", b"Subject: Shipping").replace(
        b"Test", b"Shipping?"
    )
    gateway = connect(exchange)
    incoming = gateway.get_selected("test1")
    for status in (201, 200):
        response = supervisor.post(
            path + "/import/email?language=en",
            content=incoming.raw,
            headers={"Content-Type": "message/rfc822"},
        )
        assert response.status_code == status
    url = f"{path}/{response.json()['id']}"
    run = supervisor.post(url + "/analysis", json={"version": 1}).json()
    draft = save(supervisor, url, run, run["draft"])
    address = f"{url}/drafts/{draft['id']}"
    assert supervisor.post(address + "/send").status_code == 409
    assert decide(supervisor, address) == 200
    assert supervisor.post(address + "/send").status_code == 202
    assert not exchange.sent


@pytest.mark.parametrize("response", [b'{"id":"test"}', b"[]", b"{", b"x" * 131073])
def test_http_boundary(monkeypatch: pytest.MonkeyPatch, response: bytes) -> None:
    calls = []

    class LocalConnection:
        status = 200

        def __init__(self, host, timeout):
            assert host == "gmail.googleapis.com" and timeout == 5

        def request(self, method, path, body, headers):
            calls.append((method, path))

        def getresponse(self):
            return self

        def read(self, limit):
            return response[:limit]

        def close(self):
            calls.append("closed")

    monkeypatch.setattr("support.gmail_transport.HTTPSConnection", LocalConnection)

    def fetch(url):
        return google_request("GET", url, headers={}, body=None, timeout=20)

    with pytest.raises(Unavailable):
        fetch("https://example.invalid/profile")
    if response.startswith(b'{"id"'):
        assert fetch(base + "/profile").payload == {"id": "test"}
    else:
        with pytest.raises(OSError):
            fetch(base + "/profile")
    assert calls == [("GET", "/gmail/v1/users/me/profile"), "closed"]


def test_selected_message() -> None:
    exchange = Exchange()
    gateway = connect(exchange)
    original = gateway.get_selected("test1")
    assert (
        original.provider_id == "test1"
        and original.external == reply.reference
        and original.thread == reply.thread
    )
    assert original.raw == exchange.raw
    exchange.raw = exchange.raw.replace(b"tester", b"unrelated")
    with pytest.raises(Unavailable):
        gateway.get_selected("test1")
    with pytest.raises(Unavailable):
        gateway.get_selected("../profile")


def test_exact_utf8() -> None:
    exchange = Exchange()
    status = connect(exchange).submit_once(reply)
    assert status.state == "SENT" and status.provider_id == "sent1"
    assert len(exchange.sent) == 1 and exchange.sent[0]["threadId"] == reply.thread
    mail = BytesParser(policy=policy.default).parsebytes(decode(exchange.sent[0]["raw"]))
    assert mail.get_payload(decode=True) == reply.content.encode()
    assert mail["To"] == sender and mail["From"] == desk
    assert mail["Subject"] == reply.subject
    assert mail["In-Reply-To"] == mail["References"] == reply.reference
    assert mail["Message-ID"] == reply.reference_id(desk)
    assert not mail["Cc"] and not mail["Bcc"]


@pytest.mark.parametrize(
    "change",
    [
        {"to": "outside@demo.invalid"},
        {"subject": "header\r\nBcc: other@demo.invalid"},
        {"reference": "bad"},
        {"thread": "../../"},
        {"content": ""},
    ],
)
def test_bad_request(change: dict) -> None:
    exchange = Exchange()
    with pytest.raises(Unavailable):
        connect(exchange).submit_once(replace(reply, **change))
    assert not exchange.sent


@pytest.mark.parametrize(
    "code,state",
    [(429, "FAILED"), (401, "FAILED"), (500, "UNKNOWN"), (503, "UNKNOWN"), (302, "UNKNOWN")],
)
def test_outcome(code: int, state: str) -> None:
    transport = Exchange()
    transport.status = code
    assert connect(transport).submit_once(reply).state == state
    assert len(transport.sent) == 1


def test_reconcile_without_replay() -> None:
    exchange = Exchange()
    gateway = connect(exchange)
    exchange.fail = True
    assert gateway.submit_once(reply).state == "UNKNOWN"
    assert gateway.reconcile(reply).state == "UNKNOWN"
    exchange.ids = [{"id": "sent1"}]
    assert gateway.reconcile(reply).state == "SENT"
    assert gateway.reconcile(replace(reply, content="change")).state == "UNKNOWN"
    exchange.ids *= 2
    assert gateway.reconcile(reply).state == "UNKNOWN"
    assert len(exchange.sent) == 1


@pytest.mark.parametrize("body", ["not base64@@", "A" * 90000, ""])
def test_decode_boundary(body: str) -> None:
    with pytest.raises(Unavailable):
        decode(body)
