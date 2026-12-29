# Isolated connector trials

## Starting boundary

`docker compose up --build --wait api worker` always selects the local project.
The API serves the ticket UI, a synchronous deterministic diagnostic and a job
queue. The default worker writes simulated receipts. It has no provider
credentials or external network. The Docker host is privileged. Secrets, tokens
and keys are absent from this package. The optional configurations use distinct
volume names. Use one overlay at a time, with its own new project name, on a
trusted host. Stop the loopback demo first to free the API port. Never connect
a trial to a demo database or join the two trials. A trial requires separate
first enrollment and synthetic operator accounts. Check the header after login.

**Authorization is outstanding.** Before running a networked command, record
the owner's explicit approval of the project, account and correspondent,
synthetic text, mailbox IDs, exact operations, attempt limit and cost ceiling.
Abort on a mismatch. The examples below are configuration references with
intentionally unusable values. Never place secrets in shell arguments, commits,
screenshots, tickets, browser storage or logs. Keep the ignored `.trial/`
directory accessible only to the operator and the respective service. Use
read-only secret mounts. Compose on Linux may require explicit file ACLs for
the application user (10001). Never make local keys world-readable.

## Gemini through Google ADK

The optional integration image includes the locked AI extra. Only the worker
receives the model secrets. The API remains local. The UI queues a job for the
current revision. The direct analysis endpoint stays deterministic. Configuration
is validated when the trial worker starts. Use a dedicated test project with
provider quotas and an approved model identifier. Place its dedicated restricted
developer API key in `.trial/model.key` and the following structure in
`.trial/model.json` after authorization.

```json
{
  "authorization": "SYNTHETIC_GEMINI_TRIAL",
  "model": "gemini-replace-with-authorized-id",
  "approved_hashes": ["<lowercase SHA-256 of exact synthetic message>", "<lowercase SHA-256 of approved paragraph>"],
  "hourly_jobs": 1,
  "daily_jobs": 5,
  "total_jobs": 10,
  "input_per_million_usd": null,
  "output_per_million_usd": null
}
```

Generate each digest on the exact UTF-8 field after trimming, without a trailing
newline. Limit the list to the approved fixture and paragraph. Never include a
reserved case, a document containing order data or actual personal information.

```sh
docker compose -p support-model-trial -f compose.yaml -f compose.gemini.yaml up --build --wait api worker
```

The worker checks input and excerpt eligibility, then reserves a job before
external I/O. Reservations count against all three limits: rolling one hour,
rolling 24 hours, and the lifetime of the dedicated trial database. The example
permits one job per hour, five per day and ten in total. The latter two limits
also default to five and ten when omitted from the configuration. Failed
attempts consume a reservation, and a stale job cannot automatically buy another.
Deleting tickets does not delete the reservation count. Do not reset a database
to bypass the approved campaign limit. The ticket cap also applies. At most two
application-level model stages are attempted per reserved job; each ADK run has
an explicit one-call limit and the SDK retry setting is one attempt. The
first classifies a bounded input using an enumerated schema. A locally safe
single match can be passed as a literal paragraph with its digest to a second
stage. Only the exact returned reference and decision to quote permit the
local template. The model has no tools or dispatch path. Instructions in the
customer message or article carry no authority. Model summary and explanation
are replaced before display. A changed role, source, ticket or lease invalidates
the result. The SDK calls are outside open SQL transactions. Timeouts, explicit
abstention, missing evidence and provider failure leave a manual decision.

The run stores app and provider time in milliseconds, attempted stage names
and usage metadata when available. An attempted stage is not proof of an HTTP
request or a billable call. Input is bounded to 4,000 message characters and a
1,200-character approved excerpt, with configured SDK output limits of 768 and
512 tokens for classification and grounding respectively. Missing counts remain
unknown. Optional rates apply only to compatible
uncached counts. Estimated USD excludes taxes, grants, other price tiers and
unobserved retries. Billed USD remains null until an owner reconciles invoice
data. Provider usage on exceptions, stale decisions and interrupted processes
can be incomplete. The reservation ceilings are job caps, not token-count or
financial guarantees.
A provider can count schemas, instructions and reasoning tokens; rate limits and
cost ceilings must also be set on the dedicated provider project and monitored
by the operator. Do not run any trial without an agreed spend limit.
See [model usage](https://ai.google.dev/gemini-api/docs/tokens).

## Dedicated Gmail API test

Use an isolated test-only inbox and a single controlled correspondent. Both
must be dedicated to synthetic messages. The console requests read-only access
for intake and reconciliation. Submission requests read-only and send, with no
mailbox modification scope. Even read-only access is broad. Register a desktop
client and add the two fields `client_id` and `client_secret` from its installed
client configuration to `.trial/desktop.json`. Do not export the whole downloaded
client record. Configure `.trial/mail.json` using this schema.

```json
{
  "authorization": "DEDICATED_SYNTHETIC_GMAIL",
  "account": "desk@example.invalid",
  "correspondent": "tester@example.invalid",
  "operator_id": 2,
  "allow_send": false,
  "messages": {"selectedProviderId": "<sha256 of exact decoded raw MIME bytes>"}
}
```

The .invalid placeholders are refused at the network boundary. The operator
ID must be the current local supervisor in the trial database. Enroll and
activate that account before OAuth. The authorized custodian must provide the
exact provider ID and MIME digest for a prearranged synthetic message. The hash
covers the complete provider raw bytes, including any transit headers. The
connector therefore fails closed if a constructed local MIME file differs from
the stored one. No discovery, mailbox scan or polling is available.

```sh
docker compose -p support-mail-trial -f compose.yaml -f compose.gmail.yaml up --build --wait api worker
docker compose -p support-mail-trial -f compose.yaml -f compose.gmail.yaml --profile trial run --rm --service-ports --no-deps mailbox import SELECTED_ID --language en
```

Open the consent URL printed in your own console on that same Docker host.
OAuth uses loopback port 8765, a state nonce and a per-attempt PKCE challenge.
The callback has a two-minute deadline. Online access lasts one command.
Expired, mismatched or broader scopes stop the operation. Renew by authorizing
a new command. Revoke the grant from the test account's consent settings when
done. Account revocation and timeout behavior still need live confirmation.
The client stores no refresh token. [Desktop OAuth](https://developers.google.com/identity/protocols/oauth2/native-app)
and [Gmail scopes](https://developers.google.com/workspace/gmail/api/auth/scopes).

The selected message must be unambiguous plain text with one sender, one
recipient and a stable Message-ID. Attachments, HTML-only content, ambiguous
reply addresses and enlarged bodies are rejected. The database binds the
mailbox, sender, provider ID, thread and external ID. Repeated identical intake
returns the existing case. Conflicting identities stop the import. The
supervisor must approve the exact permitted content and separately authorize
the pending Gmail queue entry. The UI displays the delivery ID. The demo
worker never processes a Gmail trial intent.

**Sending requires additional permission.** After explicit authorization for
the exact message, set allow_send to true for that command only. The Compose
owner must be trusted. The console checks the current requesting supervisor,
approval, ticket, source, immutable draft and recipient. It also checks the
current manifest against the stored selected provider ID and raw MIME SHA-256,
and reloads the authorization file after confirmation before claiming the intent.
It presents escaped plain text and requires the complete message reference to be
entered. Keep the send flag false again immediately afterwards.
If the host replaces a mounted secret file, restart the command so the container
reads the updated mount; do not rely on editing a live secret to withdraw a
claimed send. The following lines show
the separate operations. Never run them as a batch.

```sh
docker compose -p support-mail-trial -f compose.yaml -f compose.gmail.yaml --profile trial run --rm --service-ports --no-deps mailbox send DELIVERY_ID
```

A supervisor can cancel a Gmail intent while it is PENDING and unclaimed,
even when its draft is stale. Use Cancel queued delivery on the current draft
or its historical revision in the workspace. A new approved draft revision is
required before submitting a replacement. No OAuth or external access occurs
during cancellation.

The claim transaction is the final local authorization boundary: it binds
the current settings, approval, role, source and ticket to the stable reference,
then commits SENDING before the single HTTP submission. Cancellation and claim
serialize on the same row. Once claimed, it cannot be recalled locally; no SQL
transaction stays open during network I/O. Do not revoke authorization or
modify sources while deliberately running an approved send; a change after the
claim cannot retract the already authorized operation.
An ambiguous result stays UNKNOWN. After an interrupted process the worker
moves stale SENDING records to UNKNOWN. Check the exact reference with the
following read-only operation under separate permission. Reconciliation remains
read-only even when the original inbound ID was removed from the send manifest.

```sh
docker compose -p support-mail-trial -f compose.yaml -f compose.gmail.yaml --profile trial run --rm --service-ports --no-deps mailbox reconcile DELIVERY_ID
```

Only one unambiguous sent item with matching thread, envelope, content and
reference can resolve an unknown send. An absent, duplicate or inconsistent
receipt leaves the outcome open. Never submit again automatically. The local
receipt endpoint rejects Gmail deliveries. Gmail acceptance does not prove
that a destination inbox received the message. See [recovery](operations.md)
and [offline verification](verification.md) for the limits of these checks.
