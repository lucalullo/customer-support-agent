# Demo operations

## Boundaries

Keep the loopback binding and use disposable data. API and worker have the
application database password. PostgreSQL and the one-shot migration process
have the owner credential. The host can inspect both. Never expose the Docker
socket, copy the volumes to a shared computer, or print cookies or OAuth tokens.
The static client and API share an origin. Browser writes require the project
header and an allowed origin when present. Secure sessions on localhost depend
on the browser. Use Chromium or Firefox for the plain HTTP demo.

The demo worker writes only to the local delivery table. The Gmail module
models a short-lived, delegated OAuth grant for a single dedicated test inbox
with a bound correspondent. It checks the account, reads a selected raw message,
validates threading and constructs a MIME message from an approved snapshot.
The isolated REST client limits destination, response size, redirects and
retries. After an ambiguous response, positive evidence is required before
marking the delivery accepted. Review [Gmail scopes](https://developers.google.com/workspace/gmail/api/auth/scopes),
[raw intake](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/get),
[threading](https://developers.google.com/workspace/gmail/api/guides/threads)
and [sending](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/send).

A separate [trial console](trials.md) binds the approved reply to a selected
message and a dedicated correspondent. Desktop consent uses PKCE and a short-lived
in-memory access token. The production integration remains unqualified. An
ambiguous trial response can be reconciled only from an exact provider match.
Never treat a simulated receipt as proof of provider acceptance.

The optional worker can inject Gemini through Google ADK. The local Compose
project does not load AI keys, Gmail secrets or a remote delivery transport.
Before activating either trial obtain separate, explicit authorization for the
test identifiers, exact synthetic payloads, operation count and cost limit.

## Inspect and recover

- Check `docker compose ps`, `docker compose logs --tail 50 worker` and
  `http://localhost:8080/ready`. Readiness checks the API and database.
  Check the worker separately for stalled analysis or simulated delivery.
- On change of access, deactivate the user in Settings and review queued work.
  Cancel an unclaimed Gmail intent if no longer authorized.
  Investigate an unknown delivery with a supervisor using [reconciliation](review.md).
  Preserve history. Do not retry an uncertain external delivery.
- An admin can page through `GET /api/v1/audit?before=1000`. A supervisor can
  retrieve a case review bundle via `GET /api/v1/tickets/{id}/export`. It
  excludes internal notes. The `trial_submissions` list distinguishes Gmail test
  submissions in SENDING, SENT or UNKNOWN state from simulated receipts.
  An uncertain submission requires reconciliation before any further action. Check every export before sharing and restrict its
  storage. Audit metadata and historical excerpts can still be sensitive.
- Preview a policy with `docker compose run --rm migrate python -m support.retention --closed-days 90`.
  The number is an example, never a default schedule. Inspect the IDs, backups
  and applicable obligations. Only an authorized owner may add `--apply` to
  delete eligible closed cases in batches of up to 100. Open work, uncertain
  deliveries and referenced parents are protected. Duplicate fingerprints
  expire after 30 days on maintenance runs. Exports and backups need their own
  expiry policy.

## Restore rehearsal

On a disposable project with synthetic records, pause writers. From a POSIX
shell run `docker compose exec -T db bash -s < infra/restore-drill.sh`. On
PowerShell use the following to avoid CRLF inside the container.

```powershell
$drill = Get-Content -Raw -Encoding utf8 infra/restore-drill.sh
$drill.TrimEnd().Replace([string][char]13,'') | docker compose exec -T db bash -s
```

The drill streams a custom-format dump to an isolated database, compares
aggregate indicators, invalidates restored sessions, marks interrupted sends
unknown, checks the application role and counts linked reviews, evidence and
receipts. The scratch database is dropped on exit. This is a same-server
exercise. It does not cover loss of the machine. For recovery on another host,
protect a separate encrypted dump and the role provisioning material, restore
with compatible PostgreSQL tools, invalidate credentials and verify the
application in isolation before any cutover. No cross-host recovery is claimed.

[PostgreSQL backup](https://www.postgresql.org/docs/18/app-pgdump.html) · [Restore](https://www.postgresql.org/docs/18/app-pgrestore.html)
