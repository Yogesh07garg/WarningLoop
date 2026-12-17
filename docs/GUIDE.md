# Cold-wave rehearsal and interview guide

## Local reproduction

Use Windows, Python 3.12, Node 24 and a private working directory. From the root run the following commands. For a clean checkout obtain the hash-matched road data privately as in DECISIONS.md. Without that file run the grid demo only. The optional private flood review requires the separately verified tile. Never publish that tile, map captures of restricted geometry or actual device fixes.

~~~powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.venv\Scripts\python -m pytest -p no:cacheprovider -q tests
.\scripts\start.ps1
~~~

Open http://127.0.0.1:8091/ in three separate tabs. These local role tokens are only for the synthetic drill. Keep browser storage private. Do not expose this server.

## Recording outline under three minutes

1. First 20 seconds. Explain the cold-wave outreach gap and show the synthetic label. State that an acknowledgement only confirms receipt.
2. Through 55 seconds. Choose Delhi before making changes. Open the household tab, request blankets and confirm receipt. Show the coordinator still has an open assistance request. Avoid fabricated temperatures or official alerts.
3. Through 100 seconds. Build a proposal, inspect unassigned reasons, check capacity, review and approve. Show a volunteer starting a stop. Simulate progress on one edge, then review the changed proposal. Use a five-minute closure with reason and demonstrate the invalidation and reopening.
4. Through 130 seconds. Show an offline pending request, reload, reconnect and verify synchronization. Distinguish reported contact from fulfillment. Only use synthetic records.
5. Through 155 seconds. Show the three-seed measurements and explain the seed 42 tradeoff. Do not generalize beyond the workload.
6. Reserve the remaining time for actual approved AWS evidence and limitations. If unavailable, identify Docker as local emulation and leave the AWS submission gate open. Check video and repository signed out before submitting. Include OpenAI Codex assistance in the writeup.

## How the implementation works

- frontend/src/main.tsx coordinates roles and proposals. offline.ts keeps pending operations in IndexedDB. The original key survives a lost response. A household successor can advance only after the previous response commits. Volunteer reports keep their original version so a changed assignment requires review.
- backend/main.py authenticates local roles and persists the drill, events and planning attempts. A planner reads a revision, solves outside the write lock and updates only if both revision and attempt are still valid. Cancellation blocks publication but does not interrupt CPU execution. Retry is limited to three attempts. The local worker is in-process and may require recovery after a crash.
- backend/drill.py builds the pending task set and preserves an unfinished edge as a one-way virtual source. An interrupted edge triggers review. The coordinator must verify a return to the origin before releasing a blocked in-flight commitment. A scheduled road is excluded conservatively before its start. This can lengthen otherwise feasible early routes.
- backend/roads.py builds directed adjacency. Packed distance rows reduce Python object overhead. backend/allocation.py builds candidate tours and constrains CP-SAT to select one per worker without duplicate tasks. An independent replay checks path durations, eligibility, deadlines, return travel and frozen prefixes.
- backend/alerts.py parses official sources. notices.py handles consented in-app copies. delivery.py claims messages before sending. providers.py authenticates replies, while poll.py accepts only private Telegram replies in polling mode. A timeout after transmission leaves delivery uncertain.
- backend/cloud.py uses immutable pages and a conditional DynamoDB pointer. The stream feeds an audit Pipe and queue. Acknowledgements, provider deliveries and physical assistance remain distinct. Hosted gaps are recorded in CLOSURE.md.

## Practice questions

Why can a higher weighted score leave more high-priority tasks unresolved? The count threshold and weighted sum are different objectives. Explain the seed 42 example in TRIALS.md.

Why use both idempotency and revision checks? Idempotency recognizes repeated commands after lost responses. A revision check prevents a new command overwriting an intervening decision.

Why is route validation independent? A cache or solver can produce a schedule inconsistent with the graph. Try changing a leg duration by one second and verify replay rejects it. Then force a zero CP budget and inspect the validated fallback.

What would you change for production? Replace single-process jobs with durable leased workers, keep conditional writes, isolate jurisdictions and subject identities, enforce verified revocation, test signed callbacks through a protected host and test Android offline storage loss. Explain the IAM and billing gates before suggesting deployment.


## Public grid smoke · 18 December

After the build run python -m tests.public_browser from the repository root in the project environment. Uses desktop Edge on Windows, Playwright Chromium on Linux. No road or raster input. Exercises approved synthetic heatwave routes, mobile household transcript and volunteer stop, accessible names and horizontal overflow checks. CI installs the matching Playwright Chromium package during verification. The full tests.browser still requires private fixtures.

To reproduce timed events select Volunteers & drill, choose Cold wave, Flood or Heatwave, seed 91, start a timed exercise and advance six times. Expect delayed receipts, outage at minutes 10 and 15, closure from 10 through 20, volunteer 02 unavailable at 15 and restored at 30. H-001 remains interactive. Repeat a reset with the same seed for comparison. Do not assume domain calibration for any hazard.
