"""One desktop OAuth session per explicit command. No refresh token is saved."""

import base64
import hashlib
import json
import secrets
import time
from http.client import HTTPSConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

from pydantic import BaseModel, ConfigDict, SecretStr

from support.gmail import OAuthGrant, Unavailable, read_scopes, scopes

redirect = "http://127.0.0.1:8765/"


class DesktopClient(BaseModel):
    model_config = ConfigDict(extra="forbid")
    client_id: str
    client_secret: SecretStr


def exchange(
    client: DesktopClient, code: str, verifier: str, requested: frozenset[str] = scopes
) -> OAuthGrant:
    connection = HTTPSConnection("oauth2.googleapis.com", timeout=8)
    try:
        body = urlencode(
            dict(
                client_id=client.client_id,
                client_secret=client.client_secret.get_secret_value(),
                grant_type="authorization_code",
                code=code,
                code_verifier=verifier,
                redirect_uri=redirect,
            )
        )
        connection.request(
            "POST",
            "/token",
            body=body,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        response = connection.getresponse()
        raw = response.read(16385)
        if len(raw) > 16384:
            raise Unavailable("invalid_token_response")
        data = json.loads(raw)
        if (
            response.status != 200
            or not isinstance(data, dict)
            or data.get("token_type") != "Bearer"
            or not isinstance(data.get("scope"), str)
            or frozenset(data["scope"].split()) != requested
            or not isinstance(data.get("access_token"), str)
            or not data["access_token"].strip()
            or type(data.get("expires_in")) is not int
            or data["expires_in"] <= 30
        ):
            raise Unavailable("consent_invalid")
        return OAuthGrant(
            data["access_token"], requested, time.time() + min(3600, data["expires_in"])
        )
    finally:
        connection.close()


def callback(path: str, state: str) -> str:
    target = urlsplit(path)
    params = parse_qs(target.query, strict_parsing=True, keep_blank_values=True, max_num_fields=16)
    if (
        target.path != "/"
        or "error" in params
        or target.netloc
        or target.scheme
        or target.fragment
        or len(params.get("state", [])) != 1
        or not secrets.compare_digest(params["state"][0], state)
        or len(params.get("code", [])) != 1
        or not params["code"][0].strip()
    ):
        raise Unavailable("consent_denied")
    return params["code"][0]


def authorize(client: DesktopClient, *, sending: bool = False) -> OAuthGrant:
    requested = scopes if sending else read_scopes
    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    )
    results: list[str] = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:
            pass

        def setup(self) -> None:
            super().setup()
            self.connection.settimeout(8)

        def do_GET(self) -> None:
            try:
                if self.headers.get("Host") != "127.0.0.1:8765":
                    raise Unavailable("host")
                results.append(callback(self.path, state))
            except (ValueError, Unavailable):
                self.send_response(400)
            else:
                self.send_response(200)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(b"Return to the trial console.")

    params = urlencode(
        dict(
            response_type="code",
            client_id=client.client_id,
            redirect_uri=redirect,
            scope=" ".join(sorted(requested)),
            state=state,
            code_challenge=challenge,
            code_challenge_method="S256",
            access_type="online",
            prompt="consent select_account",
        )
    )
    # Compose exposes this isolated container port only to 127.0.0.1 on the host.
    with HTTPServer(("0.0.0.0", 8765), Handler) as server:
        server.timeout = 120
        print("https://accounts.google.com/o/oauth2/v2/auth?" + params, flush=True)
        server.handle_request()
    if not results:
        raise Unavailable("consent_timeout_or_rejected")
    return exchange(client, results[0], verifier, requested)
