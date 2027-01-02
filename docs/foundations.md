# Local development · v1

> Historical record from the v1.0.0 project. For the later workspace and its current verification limits, see [Focus](focus.md) and [the routing study](routing.md).

The historical reconstruction is preserved at commit
`9957b3ad12733501da12d89f5f666b0d3479b27a` (v0.1.0-capstone).
The historical files are available from the capstone tag, not this v1 snapshot.
The v1 API lives in `backend/`. Run commands from the repository root with Docker Desktop
in Linux container mode and Compose v2.24 or newer. The first build uses Docker
Hub, npm and PyPI. Use synthetic data only.

## Start the demo

```sh
docker compose up --build --wait api worker
curl http://localhost:8080/ready
docker compose exec api python -m support.bootstrap
```

Readiness returns HTTP 204. The last command prints a one-time enrollment token
to the local terminal. Keep it private. Running the command again before setup
invalidates the previous token. It expires after ten minutes. Complete setup from
PowerShell 7 with the following snippet. Use a fresh demo password (15–128
characters) and a lowercase account name (3–48 ASCII letters, digits, dot,
underscore or hyphen).

```powershell
$api = 'http://localhost:8080/api/v1'
$headers = @{ 'X-Support-Request' = '1' }
$login = @{
  username = Read-Host 'Demo username'
  password = Read-Host 'New demo password' -MaskInput
}
try {
  $setup = $login + @{ token = Read-Host 'Enrollment token' -MaskInput }
  Invoke-RestMethod "$api/auth/setup" -Method Post -Headers $headers -ContentType application/json -Body ($setup | ConvertTo-Json)
  $result = ($login | ConvertTo-Json -Compress) | curl.exe --fail -sS -H 'X-Support-Request: 1' -H 'Content-Type: application/json' --data-binary '@-' -c - "$api/auth/login"
  if ($LASTEXITCODE) { throw 'Login failed' }
  $jar = $result | Where-Object { $_ -match '^#HttpOnly_' }
  $jar | curl.exe -sS -b - "$api/auth/me"
  $jar | curl.exe -sS -b - -X POST -H 'X-Support-Request: 1' "$api/auth/logout"
} finally {
  Remove-Variable login, setup, result, jar -ErrorAction SilentlyContinue
}
```

Clients enforcing HTTPS for Secure cookies on loopback must use an appropriate
local browser or HTTPS endpoint. The bundled web client is served by the API.
The demo publishes only the loopback API. Stop services with `docker compose down`.
Retain the named volumes (data, private, client and web) for restart. Treat access
to Docker volumes and the host console as privileged. The runtime has no live
email delivery or cloud model integration; offline connector source is included.

## Identity API

All paths below are relative to `/api/v1`. Send JSON and `X-Support-Request: 1`
for writes. The only allowed browser origin is http://localhost:8080.
Sessions last eight hours, use a random opaque cookie (HttpOnly, Secure, SameSite
Strict), and store only its digest in PostgreSQL. Local passwords use Argon2id.
Login and enrollment share five-minute request limits per username and source IP.
Docker may present a single gateway address for multiple clients.

| Path | Method | Authorization |
| --- | --- | --- |
| /auth/setup | POST | Single-use token and empty user table |
| /auth/login | POST | Active account and password |
| /auth/me | GET | Active session |
| /auth/logout | POST | Clears the current cookie and invalidates its session |
| /users | GET, POST | Admin, creation also requires a role |
| /users/{id}/access | PUT | Admin changing another user's role and active flag, revokes sessions |
| /users/{id}/revoke | POST | Admin revoking all sessions of that account |

The three roles are operator, supervisor and admin. Ticket permissions are
checked by resource. Administrative access alone grants no sending rights.

## Verification

Run `sh infra/check.sh` from a POSIX shell with Compose. It creates a separate
project, checks formatting, lint and types, migrates a fresh PostgreSQL instance
up/down/up, tests the API and starts the runtime. Its exit trap removes only that
test project's containers, local images and volumes. The test service refuses to
initialize an existing users table. Never point it at a persistent database.

The backend uses Python 3.12 and uv with a committed lock. To update dependencies,
use `uv lock --directory backend` and review the diff before repeating the checks.
The demo requires local host trust. Remote hosting, TLS termination, live provider
access and secret rotation require separate verification. See the [synthetic
restore drill](operations.md).
