# Acceptance ledger

Current criterion decisions in [CLOSURE.md](CLOSURE.md). Historical checkpoints below retain earlier counts.
Each row is a task. Until linked to a run, source, environment, timestamp, command, commit, evidence and actual result are pending. Next action is implementation then integrated verification against the listed expectation. See BLOCKERS for dependencies.

|ID|Expected result and next test|Scope|Status|
|---|---|---|---|
| F01 | Fetch genuine Indian official alert, preserve provenance; repeat conditional fetch; stale/unavailable visible; terms recorded. | Mandatory | PARTIAL (source02) |
| F02 | Duplicate/update/cancel/expiry/out-of-order/unknown ref, malformed XML, timezone and boundary fixtures; no obsolete active warning. | Mandatory | PASS (cap34) |
| F03 | Real authorized household ack and inbox update coordinator within 5s local target; 20 concurrent duplicates one logical transition; help separate. | Mandatory | PASS (receipt26, local) |
| F04 | Explain deterministic priority and deadline; missing factors explicit; reviewer checks policy. | Mandatory | PARTIAL (unit07) |
| F05 | 100/500/1000 tasks, zero independent hard violations, infeasible reason and valid fallback. | Mandatory | PASS (guard01, unit18, browser25, limits02) |
| F06 | Licensed real directed graph, 1000 destinations, one-way, disconnected and route geometry; no invented paths. | Mandatory | PARTIAL (roads02) |
| F07 | Nine or more in-flight scenarios; current positions, frozen work, urgent feasibility, churn comparison, stale plan rejected. | Mandatory | PASS (flight38) |
| F08 | Close edge, affected path invalidated, valid alternate or no route; reopen and recompute. | Mandatory | PASS (unit18, browser25) |
| F09 | Real Android disconnect/reload/reopen/reconnect, duplicate retry after commit, stale conflict retained; no lost confirmed operations; report eviction limitation. | Mandatory | PARTIAL (browser13) |
| F10 | 1000+ markers, filter/list parity, route and legend, no overflow; licensed tiles and accessible controls. | Mandatory | PARTIAL (browser19) |
| F11 | Motorola foreground actual fixes, deny/revoke, accuracy/age, no further collection after stop; record latency without coordinates. | Mandatory | PARTIAL (browser13) |
| F12 | Consented real Telegram send and callback, duplicate and forged callback tests, delivery evidence. | Mandatory | PASS ([telegram21](../evidence/telegram21.md), local) |
| F13 | Optional: actual compliant SMS send and acknowledgement if supported, cost and consent evidence; otherwise optional not built. | Optional | OPTIONAL_NOT_BUILT |
| F14 | Real official WhatsApp test message and reply/callback, signature verification, recipient binding, delivery status. | Optional | PARTIAL (unit12) |
| F15 | Approved EN/HI variants preserve critical numbers/negation/location/time; human review; fallback original. | Mandatory | PARTIAL (browser13) |
| F16 | Phone playback EN/HI, pause/stop/transcript, human comprehension/pronunciation review. | Mandatory | PARTIAL (browser13) |
| F17 | Licensed raster overlay source/date/units/nodata, no live prediction claim; layer toggles and attribution. | Mandatory | PARTIAL (browser13) |
| F18 | Reproducible seed, hundreds of synthetic households, clock/events/reset, no real sends by default. | Mandatory | PARTIAL (browser13) |
| F19 | Lost ack after commit, duplicate event, worker kill, queue retry, network loss and stale plan; invariants and recovery measured. | Mandatory | PARTIAL (unit07) |
| F20 | Same scenarios and all seeds across baselines; raw metrics, independent validator, runtime/churn tradeoffs and limitations. | Mandatory | PASS (cold35) |
| F21 | Real deployed OIDC login; role/object isolation, expired/tampered token, unauthorized mutation and read denied. | Mandatory | PARTIAL (cloud02) |
| F22 | Consent revoke, retention/delete, no secrets/PII in logs or public bundle, encryption configuration verified. | Mandatory | PARTIAL (unit07) |
| F23 | Household/volunteer/coordinator full journeys, 360/1440px, keyboard, accessibility, loading/error/offline, no dead controls. | Mandatory | PARTIAL (browser22) |
| F24 | Actual AWS source-to-queue-to-store-to-client workflow, retry/DLQ, cloud logs and deployed smoke; emulator not pass. | Mandatory | PARTIAL (ddb03) |
| F25 | Approved Terraform plan/apply, second plan no unintended drift, inventory and destroy procedure; cleanup verified when authorized. | Mandatory | PARTIAL (cloud02) |
| F26 | Hosted CI lint/typecheck/tests/build, actual OIDC exchange and approved deploy; failing check blocks deploy. | Mandatory | PARTIAL (cloud02) |
| F27 | Unit/property/integration/E2E suite executed, critical paths covered, deterministic replay and regression after fixes. | Mandatory | PARTIAL (unit12, browser19) |
| F28 | Correlation trace, source stale alarm, queue/DLQ metric, redacted audit, controlled replay without duplicate effects. | Mandatory | PARTIAL (cloud02) |
| F29 | Fresh checkout setup reproducible, docs match actual code, evidence links and limitations, interview guide. | Mandatory | PARTIAL (audit02) |
| F30 | Optional: grounded answers with provenance, abstention on unknown, no invented instructions or dispatch. | Optional | OPTIONAL_NOT_BUILT |

## local01
See [results](../evidence/local01.txt) for timestamp, commit and actual checks. Windows Python 3.12, Node 24, desktop Edge. Commands in PROGRESS. F03/21 use backend/main.py with local role entry. F04/05/07/08/18 use backend/drill.py, single volunteer greedy grid, manual replanning and invalidation only. F16/23 use frontend/src/main.tsx, English audio controls untested. F27 tests/test_drill.py and tests/browser.py. F29 partial setup below. Full row expectations remain outstanding.

## unit04 / browser09
Windows Edge and Python 3.12.10. Reproduction commands and limitations in PROGRESS. F05–08 backend/drill.py and backend/main.py now support two scoped workers with independent clocks, capacity, started work and reapproval. F10/11/17/18/23/27 frontend/src/Tools.tsx, main.tsx, backend/hazard.py, tests/browser.py and test_drill.py. 10 backend tests and desktop browser journey passed. Physical GPS and provider work pending. Static layer local only. No full feature PASS declared.

## unit05 / browser10
17 Dec 2026 09:34 IST on Windows. F12/14/19/28 backend/delivery.py, providers.py, main.py and tests/test_delivery.py. Expected consent and authorization gates, duplicate enqueue suppression, ambiguous outcome preserved after actual child exit, signed status replay without acknowledgement. Actual local tests passed in [unit05](../evidence/unit05.txt). Fixture transport only. [browser10](../evidence/browser10.txt) remains desktop only. See RECOVERY for commands. No actual provider, production identity or AWS evidence.

## audit02 · 17 December 2026
All 28 mandatory rows are PARTIAL including F24, where local implementation exists and actual AWS remains unverified. F13 and F30 remain OPTIONAL_NOT_BUILT. No acceptance declared from an emulator. See [criterion-specific gaps and next steps](AUDIT.md), [chronological commands, source, evidence and commit references](PROGRESS.md) and [participant gates](PARTICIPANT.md). Historical ledger notes describe earlier snapshots.

## channel25
See [jobs23](../evidence/jobs23.md), [channel25](../evidence/channel25.md) and [current closure](CLOSURE.md). Three mandatory passes F05, F08 and local F12. All other mandatory features remain partial. No hosted validation.

## receipt26
Four mandatory passes F03, F05, F08 and F12 locally. 23 PARTIAL, 0 FAIL after the participant amendment (27 mandatory, F14 optional PARTIAL). See [receipt26](PROGRESS.md) for the acceptance evidence.

cap34 adds F02. Five mandatory PASS, 22 PARTIAL, 0 FAIL.

flight38 adds F07. 6 mandatory PASS, 21 PARTIAL, 0 FAIL.

cold35 adds F20. 7 mandatory PASS, 20 PARTIAL, 0 FAIL.
