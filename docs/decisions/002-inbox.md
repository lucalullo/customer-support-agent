# 002 · Ticket access and lifecycle

Historical design record from the ticket development phase. The v1 approval
workflow now rechecks ticket and draft revisions before simulated delivery.

One organization. Only supervisors may import local mail, view the full queue,
assign tickets or close resolved cases. Operators can open a ticket assigned to
themselves, read and annotate assigned records and resolve them. Admins handle
identities separately. Inaccessible ticket IDs return 404. Every write checks
the current revision while holding the row lock. History and audit are committed
in the same transaction. Notes are internal text, excluded from customer messages.

Manual entries use synthetic .invalid addresses. The local email importer uses a
single synthetic inbox. Treat headers as untrusted. Correlation requires an
explicit supervisor check of sender identity plus matching address and reference.
An unverified or conflicting reference cannot expose another conversation.
Repeated Message-ID with different content must be investigated. Accept only
bounded plain text without attachments. No network lookups.

New inbound messages reopen resolved and waiting cases. Closed cases retain
their timeline and receive a linked follow-up. Pending approvals must be checked
against the new ticket version when approval support is introduced.
