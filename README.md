# Customer Support Agent

**1.0.0 · Local demo · English and Italian**

A bilingual local customer-support workspace for ticket triage, source-backed
reply drafts and human-approved simulated delivery.

![Customer Support Agent overview: local workflow, technical verification and remaining limitations](project-infographic.png)

## Overview

How can a support workflow assist staff without inventing policies or sending
unapproved replies? The assistant proposes a passage from a published article
when it finds a single eligible match. A member of staff must approve the exact
draft revision and recipient before a separate simulated send. All receipts
stay in PostgreSQL. The default runtime uses deterministic rules and lexical
retrieval, not a live language model.

## Run locally

Use Docker Desktop in Linux container mode with Compose v2.24 or newer. From
the folder containing `compose.yaml`, start the API and worker together. The
first build needs network access for official images and package registries.

```sh
docker compose up --build --wait api worker
docker compose exec api python -m support.bootstrap
```

Open [localhost:8080](http://localhost:8080) in Chromium or Firefox. Enter the
one-time code in the enrollment form within ten minutes. Create a synthetic
administrator account with a unique demo password of at least 15 characters.
Use the same URL on subsequent visits. No API key, OAuth client or cloud
subscription is required. The demo accepts customer addresses ending in
`.invalid`. Use fictitious data throughout.

1. In Settings create a supervisor. In Knowledge publish a team article in
   English under Shipping with the text “Standard shipping is available at checkout.”
2. Sign in as the supervisor. Create an English ticket from
   `sample@demo.invalid` with the body “Shipping?” and category Shipping.
3. Analyze the ticket. Inspect the source and revision. Save the draft, record
   a reason and approve. Use **Simulate send** to create a local receipt.
4. Switch to Italian, open Analytics and inspect the queue. Stop with
   `docker compose down`. Named volumes retain the demo. To restart run
   `docker compose up --wait api worker`.

## Workspace

![Ticket and draft with a cited shipping policy](docs/images/review.png)

[Internal notes](docs/images/notes.png) · [Mobile ticket](docs/images/mobile.png) · [Italian analytics](docs/images/metrics.png) · [First access](docs/images/access.png) · [Account setup](docs/foundations.md) · [Operator guide](docs/workspace.md)

## Architecture

A FastAPI application and a worker share one Python codebase and one PostgreSQL
18 database. Compose builds the TypeScript and React client with Vite. The API
serves it on the loopback interface. PostgreSQL handles Italian and English
full-text retrieval, migrations, job leases and a transactional outbox.
The worker rechecks approval, identity and evidence before accepting each
intent. An ambiguous outcome requires reconciliation. No automatic replay is
allowed. [Review and recovery](docs/review.md)

- [Tickets](docs/tickets.md) include assignment, filters, notes, history,
  follow-ups and duplicate detection for synthetic RFC 822 mail.
- [Knowledge](docs/knowledge.md) uses scoped publication, versioned paragraphs,
  expiration, citations and abstention. There is no order lookup. Keep source
  documents free of order-specific assertions. Free edits outside the permitted
  wording cannot be sent.
- [Operations](docs/operations.md) covers audit events, supervisory export,
  retention, restore, connector boundaries and incident handling.

## What the tests showed

The revised rules assigned the expected category to 20 of 20 synthetic
validation messages, up from 6 of 20. These examples guided development.
All six critical bilingual families were escalated and none of four other
families were escalated unnecessarily. The 95% upper limit for unnecessary
escalation is still 49% on this small sample. The 80 reserved messages await
independent label review. [Validation details](docs/evaluation.md)

## Security and verification

Keep this single-organization demo on a trusted workstation. Accounts are
role-scoped. The application stores password hashes and revocable sessions.
Operators and supervisors work tickets. Sensitive replies require a
supervisor. Host access to Docker implies privileged access to the demo.
The base Compose project uses deterministic rules and simulated delivery, even
with credentials on the host. Separate [integration profiles](docs/trials.md)
add a queued Gemini/ADK route and an operator-initiated Gmail desktop OAuth
connector. They require separate databases, explicit authorization and synthetic
fixtures. All development checks used offline provider boundaries. There were no
real mailbox accesses, messages sent or Gemini inference charges.

Run `sh infra/check.sh` from a POSIX shell with Compose for a disposable database
check. Frontend lint and build can also be run with Node.js 24 and
`npm ci --ignore-scripts && npm run lint && npm run build` inside `frontend/`.
See [browser tests](docs/workspace.md) and [verification record](docs/verification.md).
Development verification recorded **183 backend tests passed** on PostgreSQL 18
with **91% combined statement and branch coverage**. Synthetic workflows also
passed in Chromium, Firefox and WebKit. These checks cover offline ADK runs,
a real SQL dispatch ledger, concurrent claims, cancellation of an unclaimed
Gmail intent and dispatch-time authorization checks. See the
[verification record](docs/verification.md) for scope and limitations. The single
[verification workflow](.github/workflows/verification.yml) is manual-only;
push and pull request events do not trigger it. No hosted CI result is claimed.

[Integration configuration and limitations](docs/trials.md) · [Release notes](CHANGELOG.md)

Version 1.0.0 is a **local demonstration and research prototype**, not a
production-ready support system. Independent label review, held-out scoring,
real integration checks under separate authorization, and human accessibility
and security reviews remain outstanding. Synthetic validation cannot establish
Gemini performance. The version number identifies the distributed software,
not completion of these validation gates. See the
[evaluation protocol and preliminary results](docs/evaluation.md).
The reserved corpus and private reviewer materials are deliberately excluded.

## Origin and development

Luca Lullo created the original Customer Support Agent for the Google/Kaggle
**5-Day AI Agents: Intensive Vibe Coding Course With Google**. The project was
submitted in the Agents for Business track. Version 1 is a subsequent redesign
with a ticket workspace, persistent state and human-reviewed simulated delivery.
The [historical capstone release](https://github.com/lucalullo/customer-support-agent/releases/tag/v0.1.0-capstone)
preserves the reconstructed course project separately. Version 1 contains
only its own sources, documentation and tests; it does not replace the historical
release or depend on its files.

[Course](https://www.kaggle.com/competitions/5-day-ai-agents-intensive-vibecoding-course-with-google) · [Capstone competition](https://www.kaggle.com/competitions/vibecoding-agents-capstone-project)

The original capstone was developed with Google Antigravity. The v1 redesign
was developed with substantial AI-assisted implementation, debugging, testing
and code review using OpenAI Codex, guided by the author’s project goals and
review decisions.

## License

The v1 software and associated documentation are released
under the [MIT License](LICENSE). This does not retroactively relicense the
historical capstone release. Third-party components retain their own terms.

## Author

Created by [Luca Lullo](https://github.com/lucalullo).

[Portfolio](https://www.lucalullo.dev/) · [Kaggle](https://www.kaggle.com/lucalullo) · [GitHub](https://github.com/lucalullo)
