# Operator workspace

Use Docker Compose with the API, worker and frontend built together. Open
http://localhost:8080 in Chromium or Firefox. On an empty database the page
asks for the console enrollment code. Follow the [start instructions](foundations.md).
Choose a synthetic username and a unique password for this local demo.

1. As admin, use Settings to create a supervisor and operator. In Knowledge,
   add a general policy, choose the language, category and scope, and publish
   a revision. Supervisors can have restricted articles. Only team sources
   qualify for customer drafts. An administrator cannot review tickets.
2. Sign out and sign in as a supervisor. Create a synthetic ticket or import
   plain text email. Assign it to an active operator. A new ticket created by an
   operator automatically belongs to them. Customers must use .invalid addresses.
3. Inspect the conversation and add internal notes before analysis. Use Analyze
   ticket to queue local work. Notes change the ticket version. Refresh after
   reassignment, a new message or a concurrent edit. The latest analysis reports
   source, revision and paragraph when evidence is available.
4. Save a draft and open Reviews. Compare revisions against the original text
   and check evidence, risk, recipient and reason. A supervisor handles escalated
   cases. A decision needs a reason. Approval and simulated sending are separate.
   See [review policy](review.md) for stale contexts and delivery reconciliation.
5. Analytics groups by UTC calendar day, including today. Overview and review
   counts use the same assignment boundaries as the inbox. Volumes count tickets
   created in the period. Backlog, important tickets and pending drafts describe
   current state. Latency uses observed run durations. The rejection denominator
   is the number of human decisions. Accuracy requires separate labels.

## Browser verification

Run against an **empty, disposable** database from the repository root.
Use a fresh project name per browser. The browser project removes all host port
bindings. The client contacts a container-local relay on localhost. Bootstrap
codes stay on stdin. The Linux WebKit test uses a one-day localhost certificate
trusted solely inside the disposable test container. Never export its key.
The normal HTTP demo may fail to retain Secure cookies in WebKit. Serve through
a trusted local HTTPS endpoint before relying on Safari. Keep the cookie flags.

```powershell
$testName = 'csa-v1-ui91'
$qa = @('compose','-p',$testName,'-f','compose.yaml','-f','compose.browser.yaml')
docker @qa up --build --wait api worker
docker @qa build browser
docker @qa exec -T api python -m support.bootstrap | docker @qa run --rm -T --no-deps browser chromium
```

Use firefox or webkit in a new project for the other engines. Clean up
only disposable projects that you have created. The command
`docker @qa down --volumes --rmi local` destroys the named fixture, including
its database. Keep the normal demo project separate.

The browser test checks visible login, keyboard skip, language change, restricted
admin navigation, a synthetic supervisor, publication, ticket creation, a real
worker, grounded draft, explicit review and local receipt. It checks document
overflow on five widths across key screens. Manual screen reader and usability
reviews remain outstanding. UI tests are regression checks, not certification.
