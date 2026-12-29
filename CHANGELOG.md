# Changelog

## 1.0.0

- Rebuilt the course project as a bilingual, single-organization local workspace
  using FastAPI, React, TypeScript, PostgreSQL and Docker Compose.
- Added authenticated staff roles, ticket history, assignments, notes, synthetic
  email intake and duplicate detection.
- Added deterministic bilingual routing, lexical knowledge retrieval, versioned
  source citations, conservative draft generation and supervised escalation.
- Bound human approval to exact draft revisions, recipients and source evidence.
  Added a transactional outbox, claim/cancellation controls, a simulated delivery
  ledger and uncertain-outcome reconciliation.
- Added audit events, analytics, scoped case exports, retention preview and a
  disposable database restore drill.
- Added separate, opt-in trial connectors for Gemini through Google ADK and
  Gmail through desktop OAuth, with synthetic-input authorization, dispatch-time
  checks, persistent job reservations and usage telemetry.
- Added automated backend, browser and static checks, documentation and a single
  manual verification workflow. The development suite recorded 183 passing
  backend cases and 91% combined coverage.
- Licensed the v1 software and associated documentation under MIT.

This version is a local demonstration and research prototype. Independent
benchmark scoring, live provider trials, independent security and privacy
review, manual accessibility checks and extended operational validation
remain outstanding.

## v0.1.0-capstone

Google/Kaggle course submission and historical reconstruction, available in the
[capstone release](https://github.com/lucalullo/customer-support-agent/releases/tag/v0.1.0-capstone).
Use a fresh v1 database; there is no automatic conversion of capstone data.
The MIT license for v1 does not retroactively relicense the historical release.
