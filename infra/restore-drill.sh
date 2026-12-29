#!/bin/bash
# Intended for a disposable database with synthetic end-to-end records only.
set -euo pipefail
umask 077
scratch="restore_drill_${RANDOM}_$$"
createdb -U postgres "$scratch"
trap 'dropdb -U postgres "$scratch"' EXIT
pg_dump -U postgres --format=custom --dbname=support |
  pg_restore -U postgres --exit-on-error --single-transaction --dbname="$scratch"
fingerprint(){
  psql -U postgres -XAt -v ON_ERROR_STOP=1 -d "$1" <<'SQL'
SELECT version_num FROM alembic_version;
SELECT count(*),sum(version) FROM tickets;
SELECT count(*),max(id) FROM audit_events;
SELECT count(*),max(accepted_at) FROM demo_receipts;
SELECT count(*),max(reviewed_at) FROM reviews;
SELECT count(*),sum(current_revision) FROM documents;
SELECT count(*),sum(revision) FROM document_versions;
SELECT count(*),max(id) FROM messages;
SELECT count(*),max(id) FROM ai_runs;
SELECT count(*),max(id) FROM outbox;
SELECT count(*),max(message_id) FROM trial_mail;
SELECT count(*),max(delivery_id) FROM trial_dispatch;
SELECT count(*),max(id) FROM inference_budget;
SELECT count(*) FROM outbox WHERE state='SENT';
SELECT count(*) FROM sessions;
SELECT count(*) FROM analysis_jobs;
SQL
}
original=$(fingerprint support)
recovered=$(fingerprint "$scratch")
test "$original" = "$recovered"
psql -U postgres -X -v ON_ERROR_STOP=1 -d "$scratch" <<'SQL'
BEGIN;
DELETE FROM sessions;
DELETE FROM enrollment;
UPDATE outbox SET state='UNKNOWN',lease_until=NULL WHERE state='SENDING';
UPDATE analysis_jobs SET lease_until=now()-interval '1 second' WHERE state='RUNNING';
SET LOCAL ROLE support_app;
-- Match the version reviewed at dispatch. A later note can legitimately
-- increment the current ticket version without rewriting the approved event.
DO $drill$
BEGIN
 IF EXISTS (
    SELECT FROM demo_receipts c JOIN outbox o ON c.delivery_id=o.id
    JOIN drafts d ON d.id=o.draft_id JOIN tickets t ON t.id=o.ticket_id
    JOIN ai_runs a ON d.run_id=a.id LEFT JOIN reviews r ON d.id=r.draft_id
    WHERE d.ticket_id<>t.id OR a.ticket_id<>t.id OR o.state<>'SENT' OR d.channel<>'demo'
    OR r.decision IS DISTINCT FROM 'approve' OR d.recipient<>t.customer
    OR t.version<d.ticket_version OR a.ticket_version<>d.ticket_version
    OR d.disposition='blocked' OR (d.disposition<>'ordinary' AND r.reviewer_role<>'supervisor')
    OR (d.disposition='ordinary' AND NOT EXISTS (
      SELECT FROM document_chunks k
      WHERE k.document_id=(a.result->'evidence'->>'id')::bigint
      AND k.revision=(a.result->'evidence'->>'revision')::int
      AND k.body=a.result->'evidence'->>'body'
      AND (d.content=k.body OR d.content=a.result->>'draft')
    ))
 ) THEN RAISE EXCEPTION 'Invalid historical receipt, evidence or approval'; END IF;
 IF EXISTS (
    SELECT FROM outbox o JOIN drafts d ON d.id=o.draft_id
    LEFT JOIN reviews r ON r.draft_id=d.id
    WHERE r.decision IS DISTINCT FROM 'approve' OR d.ticket_id<>o.ticket_id
      OR (d.channel='demo' AND o.state='SENT' AND NOT EXISTS (SELECT FROM demo_receipts c WHERE c.delivery_id=o.id))
      OR (d.channel='gmail_test' AND (r.reviewer_role<>'supervisor' OR
        (o.state='SENT' AND NOT EXISTS (SELECT FROM trial_dispatch g WHERE g.delivery_id=o.id AND g.provider_id IS NOT NULL))))
 ) THEN RAISE EXCEPTION 'Invalid approval or receipt ledger'; END IF;
END $drill$;
SELECT count(*) AS verified_demo_replies FROM tickets t JOIN outbox o ON t.id=o.ticket_id
  JOIN demo_receipts c ON c.delivery_id=o.id JOIN drafts d ON d.id=o.draft_id
  JOIN reviews r ON d.id=r.draft_id AND r.decision='approve'
  JOIN ai_runs a ON d.run_id=a.id JOIN document_versions v
  ON v.document_id=(a.result->'evidence'->>'id')::bigint
  AND v.revision=(a.result->'evidence'->>'revision')::int
  JOIN document_chunks k ON k.document_id=v.document_id AND k.revision=v.revision
  AND k.body=a.result->'evidence'->>'body'
  WHERE t.version>=d.ticket_version AND a.ticket_version=d.ticket_version AND o.state='SENT' AND position(k.body in d.content)>0
  AND d.recipient=t.customer;
COMMIT;
SQL
echo "Restore completed. Aggregate manifest matches."
