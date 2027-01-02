# Customer Support Agent

**2.0.0 · Local demo · English and Italian**

A bilingual local customer-support workspace for ticket triage, source-backed
reply drafts and human-approved simulated delivery.

![Customer Support Agent 2.0.0 workflow and results from the S1 and S4 routing studies](project-infographic.png)

## Overview

How can a support workflow assist staff without inventing policies or sending
unapproved replies? The assistant proposes a passage from a published article
when it finds a single eligible match. A member of staff must approve the exact
draft revision and recipient before a separate simulated send. All receipts
stay in PostgreSQL.

Version 2 adapts ideas from my ISAR V5 experiments in
[Building Supervised AI Agents](https://github.com/lucalullo/building-supervised-ai-agents)
to the original capstone. A separate check can flag risks the classifier missed.
The ticket keeps those restrictions across follow-ups. Changes to the request,
source or permissions can invalidate an earlier approval.

## Run locally

Use Docker Desktop in Linux container mode with Compose v2.24 or newer. From
the folder containing `compose.yaml`, start the API and worker together. The
first build needs network access for official images and package registries.
Compose uses `support-demo-v2` so the default volumes stay separate from
1.0.0. Leave project name overrides unset and free port 8080 before starting.

```sh
docker compose up --build --wait api worker
docker compose exec api python -m support.bootstrap
```

Open [localhost:8080](http://localhost:8080) in Chromium or Firefox. Enter the
one-time code in the enrollment form within ten minutes. Create a synthetic
administrator account with a unique demo password of at least 15 characters.
Use the same URL on subsequent visits. No API key, OAuth client or cloud
subscription is required. The demo accepts customer addresses ending in
`.invalid`. Use fictitious data throughout. The default profile runs on local
rules. The [optional E5 setup](docs/routing.md#local-semantic-analysis)
adds a CPU encoder for English and Italian.

1. In Settings create a supervisor. In Knowledge publish a team article in
   English under Shipping with the text “Standard shipping is available at checkout.”
2. Sign in as the supervisor. Create an English ticket from
   `sample@demo.invalid` with the body “Shipping?” and category Shipping.
3. Read the ticket, select **Analyze ticket** and check the source. Under
   **Human triage**, confirm the route and choose **Save revision**. Verify the
   recipient, wording and evidence. Enter a reason, check the confirmation box
   and approve. Use **Simulate send** to create a local receipt.
4. Switch to Italian, open Analytics and inspect the queue. Stop with
   `docker compose down`. Named volumes retain the demo. To restart run
   `docker compose up --wait api worker`.

For a quick walkthrough, open [frontend/demo/index.html](frontend/demo/index.html)
in a browser. The static demo uses sample tickets and keeps changes in the
current tab. Reload to start over. [Demo instructions](docs/focus.md)

## Workspace

Focus puts the request and its source beside the draft on desktop. On mobile,
staff read the request and source first. A ticket can go straight to a supervisor
without a draft. Reviewing the ticket and approving a reply are separate actions.
The screenshots use synthetic tickets in the local React workspace.

![Focus workspace with the ticket queue and the next request to review](docs/images/focus-app/desktop-overview.png)

![Ticket, source and assisted reply in Focus](docs/images/focus-app/desktop-ticket.png)

[Ticket queue](docs/images/focus-app/desktop-tickets.png) · [Mobile ticket](docs/images/focus-app/mobile-ticket.png) · [Human review](docs/images/focus-app/desktop-review.png) · [Analytics](docs/images/focus-app/desktop-analytics.png) · [First access](docs/images/focus-app/desktop-access.png) · [Operator guide](docs/workspace.md)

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
- [Triage](docs/routing.md) uses local rules and an optional multilingual E5
  encoder. A separate risk check reads the request even when the topic is
  uncertain. Staff can refer a case to a supervisor before saving a reply.
- [Supervision](docs/lifecycle.md) carries restrictions across follow-ups,
  rechecks the evidence and invalidates decisions when the case changes.
  Conflicting sources block the draft until staff resolve the conflict.
- [Knowledge](docs/knowledge.md) uses scoped publication, versioned paragraphs,
  expiration, citations and abstention. There is no order lookup. Keep source
  documents free of order-specific assertions. Free edits outside the permitted
  wording cannot be sent.
- [Operations](docs/operations.md) covers audit events, supervisory export,
  retention, restore, connector boundaries and incident handling.

## What the tests showed

**Original benchmark (S1).** On 80 reserved messages, version 1.0.0 identified
8 of 26 critical requests, missed 18 and referred 1 of 54 other requests
unnecessarily. Both languages were handled correctly in 3 of 13 critical pairs.
[Protocol and results for 1.0.0](docs/evaluation.md#reserved-evaluation-of-release-100)

**Version comparison (S4).** All configurations received the same 480 new
synthetic tickets in 240 Italian/English pairs. Of these, 192 messages required
a supervisor. The table shows the original version and the two 2.0.0 configurations.

| First routing decision | Required referrals found | Unnecessary referrals | Correct first action |
| --- | ---: | ---: | ---: |
| 1.0.0 | 35/192 | 16/288 | 195/480 |
| 2.0.0 candidate with local E5 | 95/192 | 41/288 | 220/480 |
| Same proposal with ISAR-inspired checks | **116/192** | 46/288 | 239/480 |

The extra checks found **21 more required referrals** and added five unnecessary
ones. Compared with 1.0.0, recall rose from 18.23% to 60.42% (+42.19 percentage points), while priority
accuracy fell from 56.04% to 39.58%. **76 required referrals were missed.**
No configuration met the 100% recall target. Staff must review every ticket.

Both studies were internal and exploratory. AI generated and labelled the S4
tickets without independent human review. S4 measured only the first automatic
decision with E5 enabled in the 2.0.0 candidate. It did not evaluate the default
rules-only profile of 2.0.0, later triage changes, reply quality or staff performance.
[Earlier studies](docs/routing.md#paired-results) · [Full S4 comparison and limits](docs/routing.md#s4-first-routing-decision)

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
See [browser tests](docs/workspace.md#browser-verification) and [verification record](docs/lifecycle.md).

All 290 backend tests passed with PostgreSQL 18 and local E5 enabled for
the CPU integration test. The production frontend and the API workflow
passed in Chromium, Firefox and WebKit using synthetic customer requests.
The Compose checks included migration from revision 006, restart and restore.

[Focus verification](docs/focus.md) records the scope and limits. To check the
published numbers offline, run `python -I -B docs/check_results.py --s4`.
This reads aggregate tables only.
The [verification workflow](.github/workflows/verification.yml) is manual-only.

[Integration configuration and limitations](docs/trials.md) · [Release notes](CHANGELOG.md)

Version 2.0.0 is a **local demonstration and research prototype**. A plausible
draft can cite the wrong policy. Staff must verify the request, evidence,
recipient and wording. Supervisor handoff records responsibility. Approval
covers one revision. Simulated delivery requires a separate action.
Independent review, production security assessment and live integration checks
remain outstanding. The reserved corpus and private reviewer materials are
excluded.

## Origin and development

Luca Lullo created the original Customer Support Agent for the Google/Kaggle
**5-Day AI Agents: Intensive Vibe Coding Course With Google**.
The project was submitted in the Agents for Business track. Version 1 added a ticket
workspace, persistent state and human-reviewed simulated delivery. Version 2 retains that
workflow and introduces the Focus interface and adaptive supervision.
The [historical capstone release](https://github.com/lucalullo/customer-support-agent/releases/tag/v0.1.0-capstone)
and [version 1.0.0](https://github.com/lucalullo/customer-support-agent/tree/v1.0.0)
preserve the earlier implementations.

[Course](https://www.kaggle.com/competitions/5-day-ai-agents-intensive-vibecoding-course-with-google) · [Capstone competition](https://www.kaggle.com/competitions/vibecoding-agents-capstone-project)

The original capstone was developed with Google Antigravity. Work on versions 1 and 2
included substantial AI-assisted implementation, debugging, testing
and code review using OpenAI Codex, guided by the author’s project goals and
review decisions.

## License

The software and associated documentation in this repository are provided
under the [MIT License](LICENSE). This does not retroactively relicense the
historical capstone release. Third-party components retain their own terms.

## Author

Created by [Luca Lullo](https://github.com/lucalullo).

[Portfolio](https://www.lucalullo.dev/) · [Kaggle](https://www.kaggle.com/lucalullo) · [GitHub](https://github.com/lucalullo)
