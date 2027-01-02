# Changelog

## 2.0.0

- Isolated the default Compose project as `support-demo-v2` to keep version 1 volumes separate.
- Updated the bilingual ticket workspace and offline walkthrough in Focus.
- Added optional local multilingual analysis and separate risk assessment.
- Adapted ISAR V5 verification, retained restrictions and bounded recovery
  to source selection, drafts, human triage, approval and dispatch.
- Added [S1](docs/evaluation.md#reserved-evaluation-of-release-100) for the frozen
  1.0.0 release and [S4](docs/routing.md#s4-first-routing-decision) for the
  same-ticket comparison of 1.0.0 and the 2.0.0 candidate with local E5.
- After S4, added standalone human triage and supervisor referrals without a
  draft. A new customer message requires a fresh check. Migration
  `007_triage` preserves prior restrictions. Policy revision 6 requires
  fresh analysis for older drafts. Back up existing data before migration.
  Verified migration from 006 to 007, synthetic database restore and the
  review workflow in all three browser engines. See [checks](docs/lifecycle.md).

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
