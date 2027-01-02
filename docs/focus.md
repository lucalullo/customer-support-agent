# Focus workspace and static portfolio demo

The app and the portfolio have different trust boundaries. The first gallery comes from the **static simulation**, with invented customers. The local app relies on its existing API, identity checks and database. Do not use the portfolio to make decisions or send support messages.

## Try a review

1. Open the demo, enter the workspace and select **#1248**. Open the shipping article. Compare the customer’s message with the cited passage and reply.
2. Keep the supported text or use the excerpt. Record the human triage decision and save the revision for review. A referral blocks the simulated send. Check recipient, source and wording, enter your reason and choose approve or reject. An unsupported rewrite can be rejected, but its approval is blocked in this illustration.
3. On approval inspect the recipient and version. Simulated delivery requires a second action and a separate confirmation. Cancel and choose Edit to invalidate the decision. Recheck the source, then save and review again. No outgoing transport exists.
4. Open **#1247** as the demo supervisor, enter a reason and select **Take over**. Resolve it separately without sending a reply. You can also enter an invented request and run the local analysis. Settings switches the illustrative role. The queue opens on demand. Escape closes it. Use Analytics to review local events. Reset restores the sample queue. The original message stays in its own language.
5. The interface is bilingual. On a phone use Menu to reach language and reset. Try the search with no matching tickets. Use internal notes for fictional text only.

| Static screen | Desktop | Phone |
| --- | --- | --- |
| Entry | [Desktop](images/focus/desktop-access.png) | [Mobile](images/focus/mobile-access.png) |
| Overview | [Desktop](images/focus/desktop-overview.png) | [Mobile](images/focus/mobile-overview.png) |
| Inbox | [Desktop](images/focus/desktop-tickets.png) | [Mobile](images/focus/mobile-tickets.png) |
| Source and assisted response | [Desktop](images/focus/desktop-ticket.png) | [Mobile](images/focus/mobile-ticket.png) |
| Human review | [Desktop](images/focus/desktop-review.png) | [Mobile](images/focus/mobile-review.png) |
| Activity | [Desktop](images/focus/desktop-analytics.png) | [Mobile](images/focus/mobile-analytics.png) |

### Scope and limits

- Seven sample tickets draw on 12 newly written synthetic language examples. Initial outcomes come from the original local provider and first routing decision on these examples only. Their recorded outputs are fixtures. [Browser rules](../frontend/demo/routing.js) adapt the public deterministic triage and safety patterns to JavaScript for new inputs. They are illustrative. Regex boundaries, Unicode, incomplete context and rule precedence can affect results. Source lookup, editing checks, history, receipts, timestamps, role switching and articles are simulations. Chart volumes are an example series. Decision totals include sample history and session actions.
- Only use invented text. One page keeps its own data in memory. Reset, logout and reload discard the session. No shared login, server storage, outbound mail, model or API billing. The local guard limits a session to 20 extra tickets, subjects to 115 characters, messages to 600 and drafts to 4,000. It rejects common contact, link and credential patterns. These checks do not anonymize input. Browser permissions are illustrative and can be changed through developer tools. Hosting access logs and traffic controls are the publisher’s responsibility.
- The local React app uses the existing FastAPI permissions, versions, supporting evidence, recipient, review checks, delivery channel and audit history. Access setup, imports, administration, source publication, team controls, job status, receipts and reconciliation stay in the local app. Settings, knowledge and navigation reflect the signed-in role. Keep the local stack on loopback. A future live trial would need its own isolated backend, short-lived visitor identities, synthetic tenants, server-enforced authorization, session limits, request quotas, database cleanup and a simulated outbox with real delivery and provider integrations disabled. That stack is outside this static publication.

## Frontend review

The Focus workspace places the request, evidence and proposed reply in reading order. A ticket queue is accessible from the detail view. Mobile navigation returns focus to the trigger when dismissed.

In the React app, [human triage](workspace.md#work-a-case-in-focus) can be recorded without a reply. A referral enters Reviews even without a draft. A verified follow-up requires a fresh check. The static demo illustrates supervisor takeover with a simpler, in-memory workflow.

The app and demo use separate entry points and share local font declarations. The production frontend image copies only the typography and fonts from the demo directory. App maintenance stays in React and TypeScript. The quick queue filters the currently fetched page. Approval requires checking the saved version. Local edits hide the decision and send actions. A saved change needs fresh review. Server-side checks remain authoritative.

### Local verification

From a clean checkout:

- Use the existing [workspace instructions](workspace.md) for a fresh, isolated synthetic environment. Use the locked frontend dependencies and the project’s Node version. In `frontend/`, run `npm ci --offline --ignore-scripts --no-audit --no-fund` only with a fully populated local cache. Then run `npm run lint` and `npm run build`. Follow the browser fixture instructions in the workspace guide to exercise the real API, queue, responsive menu, review, approval and simulated delivery. Keep demo mode and an isolated test database. App captures go to `docs/images/focus-app/`.
- With the local Playwright and axe-core dependencies available, run `node tests/portfolio.cjs` from `frontend/`. Set `FOCUS_BROWSER` to an installed compatible Chromium-family executable if needed. This independent file-based test covers the simulation only. It also checks the browser rules against the 12 new example outputs. No model or private inputs are required.
- The [aggregate consistency check](check_results.py) runs with Python 3.11+ from the project root using `python -I -B docs/check_results.py --s4` for S1 and S4. It reads published tables only. It does not rerun the held-out evaluation.

### 2.0.0 browser results

Each run used a fresh synthetic database and the production React bundle.
The Playwright image specified by the browser Dockerfile supplied the
three Linux engines. The demo ran locally with networking disabled.

| Engine | React and API | Demo layout checks | Demo accessibility scans |
| --- | --- | ---: | ---: |
| Chromium | Passed | 340 | 112 |
| Firefox | Passed | 340 | 112 |
| WebKit | Passed | 340 | 112 |

The React path covers enrollment, switching languages, keyboard navigation,
ticket analysis, evidence inspection, triage, editing, renewed approval,
simulated delivery and history. The workflow checks page overflow at
1440, 1024, 768, 375 and 320 px. The static suite checks twelve synthetic
routing decisions, six dialogs, keyboard access and session controls.
The galleries use Chromium and fictional accounts. The API gallery uses
the larger synthetic capture fixture. Automated axe checks sample specific
states. Manual assistive technology testing remains open.

The Linux runs used the project's loopback setup, including local TLS for
WebKit. On Windows, the supplementary Firefox run stopped in the axe
random-number helper and WebKit did not focus the skip link on Tab.
Chromium completed both paths there. The Linux passes establish the
documented container workflow. Windows compatibility needs further review.

### React app gallery

These Chromium captures use the API and synthetic accounts. The first screen shows one-time setup before credentials are entered. Each mobile link opens a full-height capture.

| Screen | Desktop · 1440 px | Mobile · 390 px |
| --- | --- | --- |
| Account setup | [Desktop](images/focus-app/desktop-access.png) | [Mobile](images/focus-app/mobile-access.png) |
| Overview | [Desktop](images/focus-app/desktop-overview.png) | [Mobile](images/focus-app/mobile-overview.png) |
| Inbox | [Desktop](images/focus-app/desktop-tickets.png) | [Mobile](images/focus-app/mobile-tickets.png) |
| Ticket and draft | [Desktop](images/focus-app/desktop-ticket.png) | [Mobile](images/focus-app/mobile-ticket.png) |
| Human review | [Desktop](images/focus-app/desktop-review.png) | [Mobile](images/focus-app/mobile-review.png) |
| Activity | [Desktop](images/focus-app/desktop-analytics.png) | [Mobile](images/focus-app/mobile-analytics.png) |
