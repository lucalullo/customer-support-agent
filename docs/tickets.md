# Local ticket API

Follow [first access](../README.md#run-locally) and create an operator and a supervisor.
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
sort (recent, oldest or action) and q. Search is a literal case-insensitive substring
over subjects and customer messages. Internal notes are excluded. Both counts
apply to the entire authorized, filtered result before pagination. Inspect
GET /tickets/{id} for conversation, notes, history and the current version.

PATCH /tickets/{id} accepts a version plus changes, e.g.
`{"version":1,"status":"OPEN"}`. Use a numeric assignee or null to unassign.
POST /tickets/{id}/notes takes version and body. On 409, reload and reconcile
the update with the current state. Ticket state changes do not deliver a message.

## Human triage

The API returns `triage_state` independently of the ticket status. Use
[POST /tickets/{id}/triage](review.md#human-triage-without-a-draft) to record
a check or referral without composing a reply. Saving a draft also requires
an explicit screening decision. Direct edits to `triage_state` are rejected.

| State | Meaning |
| --- | --- |
| `pending` | Read the customer's request and check the risk and required authority. |
| `checked` | Staff completed the first check. Ordinary handling can continue. |
| `referred` | A person or a routing check flagged the ticket for a supervisor. |
| `supervised` | A supervisor checked the case. The thread remains restricted. |

Staff may open a ticket while a check is pending. Moving it to either waiting
state or resolving it requires `checked`, or `supervised` with a supervisor
performing the change. Only a supervisor can close a resolved ticket.
Changing to or from the privacy category requires supervisor handling. Reopen
a resolved ticket before making that change. A standalone referral on a resolved
ticket reopens it. Closed tickets keep their original history.

## Synthetic email

POST /tickets/import/email?language=it with Content-Type: message/rfc822
and the raw UTF-8 bytes of [a sample](../backend/tests/data/returns.eml).
Limit 65536 bytes, plain text, one From, To, Subject and Message-ID. Provide
In-Reply-To and verified=true only after checking the synthetic sender's
identity. The flag is the supervisor's assertion in this local demo.

A first import returns 201. Replaying identical bytes returns 200 with the
original ticket ID. A changed payload reusing that ID returns 409. Investigate
before importing another version. A verified follow-up on an existing, unclosed
thread reopens the ticket. An ordinary thread returns to `pending`. A restricted
thread returns to `referred` for a fresh supervisor check. The new ticket
version invalidates previous drafts and approvals. A verified reply on a closed
case starts a linked ticket. Unverified references start separate conversations.
The demo has no external mailbox or order lookup.
