# Review and the local delivery queue

Start Compose with `docker compose up --wait --build api worker`. Calling
`docker compose up --wait api` alone leaves queued work pending. Demo receipts
are local PostgreSQL records. There is no email transport in this worker.
No environment variable changes this behavior.

Paths below are relative to /api/v1/tickets/{id}. Require an authorized session.
Use the revision read from the ticket. An internal note changes this revision too.

1. POST /analysis-jobs with version. GET /analysis-jobs reports job state.
   One job exists per ticket revision. A claim has a 30-second lease and at
   most three attempts across crashes. POST /analysis is the explicit synchronous
   rerun path. The limit is three recorded analyses per ticket. The demo has no
   paid provider. Classification and one optional independent review stage share
   five seconds of cooperative timeout. Provider failure requires manual action.
   Ambiguous requests permit a clarification. Multiple sources require inspection.
   The reviewer may only increase caution. Demo review uses rules, not a second
   independent model. Source retrieval excludes notes and earlier customers.
2. GET /drafts returns the current run and prior revisions. Use POST /drafts
   with version, run_id, previous (0 for a first draft) and body. Each edit
   persists a new immutable record. The demo permits the proposed text or its
   exact supporting paragraph. Acknowledgment and clarification alternatives
   require a supervisor. Arbitrary edits can be stored but remain blocked.
   This conservative limit is intentional in the absence of an order system.
3. POST /drafts/{draft_id}/review with decision (approve or reject) and a
   reason. Operators can review ordinary assigned cases. Supervisors handle
   escalation. Blocked content must be corrected and re-evaluated. A rejection
   is final for that draft. Nothing is queued on approval alone.
4. POST /drafts/{draft_id}/send creates one intent per inbound message.
   Eligibility is checked during review, enqueue and execution. Changed
   revisions, stale sources, revoked permissions and changed policy invalidate
   review. Historic decisions stay visible. A new review requires a new draft.
   The ticket status remains independent of delivery.
5. The local worker claims a pending intent under a short transaction with
   SKIP LOCKED. It validates again under lock and atomically records acceptance
   and SENT. An expired sending lease becomes UNKNOWN. A supervisor may POST
   /deliveries/{delivery_id}/reconcile. Receipt presence determines SENT or
   FAILED for this *local* adapter. No replay is automatic. A real mailbox
   uses the [dedicated verification command](trials.md). The default worker only
   prepares demo receipts. For a Gmail test channel, both approval and queuing
   require a supervisor. The committed queue entry still requires separate
   console confirmation to cross the provider boundary.
6. A supervisor can POST /deliveries/{delivery_id}/cancel for a Gmail PENDING
   intent that has no dispatch record. The original decision and cancellation
   audit event remain visible. Cancellation cannot change SENDING, UNKNOWN,
   SENT or FAILED; a replacement requires a new approved draft revision. The
   same outbox row serializes this operation against an external claim.

Audit metadata uses IDs and outcomes. Ticket and review data, including excerpts,
live in access-controlled tables. A stored historical excerpt is retained as
evidence even when a newer revision has withdrawn it from active search.
Only material published to the whole team can appear in the evidence record.
Never publish individual order, financial or personal details in these sources.
