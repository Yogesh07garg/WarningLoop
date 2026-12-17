# Acceptance audit · December 17, 2026

Reviewed local source, handoff, project, feature, architecture, schema, API, security, algorithms, UI, integration, winter, testing, deployment, implementation, submission and completion contracts. Compare the original acceptance text in [the ledger](FEATURE_LEDGER.md). Each row below identifies the remaining work. No mandatory feature is signed off. The private feasibility material is not evidence for these results.

|ID|What is still needed for acceptance|
|---|---|
|F01|Confirm publisher rights and sustained freshness monitoring. Only one linked SACHET CAP per sample. Historical Dense Fog was expired, not a cold-wave emergency. No IMD credentials or live winter feed proof.|
|F02|Integrate revision targeting and an explicit activation/cancellation flow for consented recipients. Test real cancellation and unavailable ancestors. Current preview is bounded, public CAP 1.2 only, polygons/circles without an administrative-code resolver.|
|F03|Measure authenticated end-to-end receipt latency against five seconds, verify inbox across deployed identities, and complete per-recipient persistent notification history. Twenty duplicate retries covered locally.|
|F04|Expose reviewed, versioned policy configuration, treatment of unknown factors and evidence of coordinator review. Current factors and weights are synthetic.|
|F05|Extend candidate tours to full insertion and broader time-window conflicts, include reason-specific infeasibility diagnostics and separately measure worst-case matrix construction. Current CP-SAT selects from candidate routes with validated fallback.|
|F06|Bundle a redistributable data acquisition path including turn restrictions and barrier/access review, surface snapping failure to the coordinator, and check against independent raw-way samples. Current OSM snapshot uses an absolute hash and local data prerequisite.|
|F07|Extend frozen stop handling to mid-edge interruption, coalesced event streams and actionable plan diffs. Validate field position updates separately. No actual dispatch.|
|F08|Add arbitrary segment selection, reason, closure start/end scheduling and impact preview. Current editor toggles a single modeled link or first road segment.|
|F09|Physical Android offline close, reopen, retry and storage eviction. Partial queue covers household responses and contact outcomes. Confirm behavior with revoked assignments and multiple dependent edits.|
|F10|Map/list parity at 1,000 markers passed. Add keyboard-equivalent marker navigation, distinguish workers on the map and verify a licensed background layer. Existing Leaflet view uses a blank background.|
|F11|Physical phone denial, permission revocation and measured accuracy/latency, opt-in scoped position service and privacy review. Current GPS only reports metadata on device.|
|F12|Telegram bot and private binding setup, protected callback hosting or polling, verified real send and receipt. Outbox/HTTP fixture checks do not prove delivery.|
|F13|Optional SMS omitted.|
|F14|Meta test setup, verified recipient and session, protected callback, actual acceptance, delivery and response with duplicate/status reconciliation. Multi-event webhook batches and status-before-acceptance races need work.|
|F15|Human EN/HI review of place, numbers, instructions, negation and times. The Hindi copy is a rehearsal draft. No automatic translation of official safety text.|
|F16|Motorola voice availability, pause/resume, listening comprehension and pronunciation. Verify missing Hindi voice fallback on that device.|
|F17|Resolve adjacent JRC licensing notices before distribution. Confirm code-to-depth legend with publisher. Local review shows static class codes and nodata only.|
|F18|Add replayable timed scenario streams, non-winter exercise selection and full reset/event evidence. Grid and Delhi synthetic winter runs exist.|
|F19|Measure repeated recovery latency and failure windows across actual queue redelivery, source outages and device restart. Current child-exit, timeout, duplicate and post-commit failures are local.|
|F20|[roads02](TRADEOFFS.md) includes all three scales and seeds on grid and Delhi. Still need independent repeated runtime distributions, measured per-method peak memory, equal-budget sensitivity and simulated acknowledgement curves. Unassigned tasks are modeled misses.|
|F21|Test actual hosted Cognito login, role and tenant isolation, expiry, key rotation and revocation. Signed-key fixture and separate trusted localhost role selector only. Single synthetic jurisdiction.|
|F22|Complete subject retention/export/deletion, purge pending data on explicit revocation with no silent loss, exercise encryption and log scans in hosted environment. No exact personal GPS stored.|
|F23|Complete accessible keyboard and screen reader checks, empty/error/loading state coverage, all controls on real phone and hosted role journeys. UI does not provide all screens in UI_UX_SPEC.|
|F24|Run actual AWS source ingestion through client and worker, exercise SQS retries/DLQ and CloudWatch traces. Current hosted code uses the synthetic grid and audits operation inserts. No hosted provider, official-source or Delhi path yet.|
|F25|Approved inventory, credits and region check, private state bootstrap, reviewed plan, apply, drift and authorized cleanup. Validate throughput, concurrency and IAM quotas.|
|F26|Actual hosted job, protected environment, GitHub OIDC exchange, failure gate, deployment, rollback and smoke. Current publish job only handles static assets.|
|F27|Expand property suites, CI browser tests with reviewed data acquisition, automated accessibility and hosted/phone/provider regression. Local results linked in PROGRESS.|
|F28|Add hosted source-stale, latency and provider alarms, full correlation across retries, controlled replay UI and verified cloud recovery. Current local audit omits some webhook and denial events.|
|F29|Reproduce on a clean checkout, complete product README, public data permissions, architecture/runbooks, interview guide, modification exercises, AI disclosure, final evidence and signed-out demo checks.|
|F30|Optional chatbot omitted.|

## Cross-cutting differences
API_SPEC proposes separate versioned resources, sync batches, cursor pagination and jobs. The current UI uses a single bounded drill, inline planning and full snapshot polling. Local SQLite stores aggregate JSON with transactional version checks and idempotency. The cloud adapter implements a smaller subset. Larger plans must be staged with a conditional pointer before hosted use. Terraform validation does not prove AWS authorization, billing, scaling or operational correctness. Timings reflect this Windows machine only. [Participant steps](PARTICIPANT.md) and [cloud review](CLOUD.md) are separate gates.

## Checkpoint · December 17 · supersedes corresponding local gaps above

- F02/F03. Coordinator publication uses reviewed source snapshots, consent, geometry and revision expiry. Supersession and cancellation are applied on source check. Updated copies require fresh review. One household identity, no installed administrative registry, no automated feed monitor or live cancellation proof. Browser19 measured 1.960 seconds locally.
- F05/F07/F20. All positions after frozen prefixes are evaluated in a candidate construction. Unselected rows have diagnostics and route changes show old and new stops. No proof of optimality or global infeasibility. Mid-edge continuity, broader windows and worst-case matrix work remain.
- F10/F23. Grid schematic, role screens, navigation links and queue explanations were exercised on desktop Edge. Full separate views, licensed road background and device accessibility remain.
- F12/F14. Local polling mode, batch callbacks and early statuses have fixtures. Real provider validation remains pending.
- F24. Staged pointer publication and opt-in verified Delhi data path exercised in DynamoDB Local. No deployed source, provider or async planner. See CLOUD.md.
