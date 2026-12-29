# 001 · Local demo architecture

Historical design record from the first development phase. The worker and
review workflow are implemented in v1 for local simulation; live integration
remains outside the runtime.

Decision: use a modular FastAPI application and PostgreSQL 18. The API uses a
non-owner login. A one-shot migration process holds a transaction-scoped advisory
lock and uses a separate owner credential. The first database start generates
random credentials inside project volumes. Only the API has a published port,
bound to loopback. Keep the capstone environment and cloud manifest separate.

A future worker shares the domain and database. PostgreSQL owns job state,
ticket revisions, reviews and delivery intents. No remote call belongs inside a
database transaction. Model sessions are disposable. Demo delivery is local only.

| Boundary | Threat | Control or required check |
| --- | --- | --- |
| Browser → API | Forged requests, replay, session theft | Host and origin checks, custom header, opaque expiring sessions and revocation |
| Console → setup | Default admin or concurrent enrollment | Random expiring token, one database transaction under a lock |
| API → database | Excess permissions and audit changes | Separate migration role, append-only audit grants, parameterized SQL |
| Email → ticket | Forged thread or malicious markup | Require verified association before joining conversations, text-only rendering |
| Knowledge → model | Unauthorized sources or invented order facts | Filter before retrieval, require verified evidence, fall back to human review |
| Approval → delivery | Stale context, duplicate or ambiguous sends | Bind approval to revisions, recheck permissions and reconcile uncertain outcomes |

The last three boundaries are design constraints for subsequent increments.
The demo trusts the local Docker administrator. Database backups must include a
tested credential recovery procedure. At the time of this decision, licensing remained undecided. The v1 snapshot
now uses MIT; see the root LICENSE.
