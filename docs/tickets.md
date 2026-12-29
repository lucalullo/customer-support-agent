# Local ticket API

Follow [first access](foundations.md) and create an operator and a supervisor.
Use only synthetic customers under .invalid. Render every string as text.
All examples refer to /api/v1 and require the session cookie. Include
X-Support-Request: 1 on writes. Use the role matrix in [decision 002](decisions/002-inbox.md).

## Manual intake

POST /tickets accepts the following JSON.

```json
{
  "customer": "shopper@demo.invalid",
  "subject": "Reso della giacca",
  "language": "it",
  "body": "Quali sono le condizioni per il reso?",
  "category": "returns",
  "priority": "normal"
}
```

GET /tickets supports status, category, priority, assignee, page, size,
sort (recent or oldest) and q. Search is a literal case-insensitive substring
over subjects and customer messages. Internal notes are excluded. Both counts
apply to the entire authorized, filtered result before pagination. Inspect
GET /tickets/{id} for conversation, notes, history and the current version.

PATCH /tickets/{id} accepts a version plus changes, e.g.
`{"version":1,"status":"OPEN"}`. Use a numeric assignee or null to unassign.
POST /tickets/{id}/notes takes version and body. On 409, reload and reconcile
the update with the current state. Closing a case requires resolution first.
Ticket state changes do not deliver a message.

## Synthetic email

POST /tickets/import/email?language=it with Content-Type: message/rfc822
and the raw UTF-8 bytes of [a sample](../backend/tests/data/returns.eml).
Limit 65536 bytes, plain text, one From, To, Subject and Message-ID. Provide
In-Reply-To and verified=true only after checking the synthetic sender's
identity. The flag is the supervisor's assertion in this local demo.

A first import returns 201. Replaying identical bytes returns 200 with the
original ticket ID. A changed payload reusing that ID returns 409. Investigate
before importing another version. New email on a closed case starts a linked
ticket. Unverified references start separate conversations. The demo has no
external mailbox or order lookup.
