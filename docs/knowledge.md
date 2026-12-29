# Knowledge and triage · v1 demo

Use /api/v1 with the session and request header in [first access](foundations.md).
The administrator writes POST /documents with title, language (it or en),
category, scope (team or supervisor), body and optional valid_until including
timezone. Store only general policies. No customer information or order facts.
Paragraphs separated by a blank line become addressable passages up to 1200
characters. Creation returns an ID and revision. PUT /documents/{id}/publication
accepts revision and state (active or archived). POST /documents/{id}/revisions
requires the previous revision and the full new article. Editing withdraws the
previous version from active retrieval until a new revision is published.

GET /documents lists currently visible titles. GET /documents/search accepts q,
language and category. GET /documents/{id}/revisions/{revision} returns visible
content. Administrators can inspect the revision history. PostgreSQL applies
language-specific text analysis and access filters before ranking. Supervisor-only
passages are excluded from customer excerpts, including for supervisor requests.

POST /tickets/{id}/analysis with the current version returns a persisted run.
Only an authorized ticket user may submit it. The demo reads the latest
customer message, excludes notes and uses a deterministic classifier. A single
matching team passage may yield a quotation with a reference to its precise
revision and position. Absence of evidence, competing matches, multiple turns,
application rules or provider failure can leave the draft empty. The lexical
filters can miss paraphrases. Matching alone does not establish relevance.
The operator must inspect the source and verify the intended context. Nothing
in this endpoint authorizes transmission or accesses orders.

The base deployment uses local rules. A [separate worker profile](trials.md)
uses Google ADK with a Gemini client. Only the exact SHA-256-approved fixture
and a matching customer-visible article excerpt can leave the trial. A second
model stage can select that excerpt, abstain or escalate. The application
constructs the only valid quote and checks the source again at review and send.
A real runner was exercised with a stubbed model boundary. Live model quality,
cost and reliability are still unknown. No vector extension is required.
