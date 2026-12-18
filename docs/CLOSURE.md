# Closure matrix / 18 December 2026

[Release44 tests and limits](../evidence/release44.md) · [Local SAM acceptance](../evidence/sam43.md) · [Gate32 parity and tests](../evidence/gate32.md) · [Provisioning decision](APPROVAL.md)

27 mandatory, 8 PASS, 19 PARTIAL, 0 FAIL for the mandatory feature contracts. F13 OPTIONAL_NOT_BUILT. [F30 PARTIAL](../evidence/experience57.md) · role-scoped guided answers and abstention, incomplete alert grounding. External subtests without evidence remain unverified. Release incomplete. See PROGRESS.md for command and run mapping.

|ID|Acceptance contract|Result|Evidence or implemented subset|Remaining gate or limit|
|---|---|---|---|---|
|F01|Fetch genuine Indian official alert, preserve provenance; repeat conditional fetch; stale/unavailable visible; terms recorded.|PARTIAL|source02 retrieval and expiry | gate31 simulated 304 and sustained 429 recovery passed. Source44 live 200/304 and digest matched. Source52 verified browser retrieval. Permission required for reuse. Sustained reliability and quotas open|
|F02|Duplicate/update/cancel/expiry/out-of-order/unknown ref, malformed XML, timezone and boundary fixtures; no obsolete active warning.|PASS|[cap34](../evidence/cap34.md) synthetic CAP through SQLite API, ancestor backfill, administrative matches and cancellation replay|Local lifecycle contract. Live coverage tracked under F01.|
|F03|Real authorized household ack and inbox update coordinator within 5s local target; 20 concurrent duplicates one logical transition; help separate.|PASS|[receipt26](PROGRESS.md) 1.970 s, independent help, 20 concurrent duplicates, stale reset and wrong target denial | Local single authorized drill household. Multi-recipient history and hosted auth remain open|
|F04|Explain deterministic priority and deadline; missing factors explicit; reviewer checks policy.|PARTIAL|winter-v1 unknown factors visible with zero contribution, gate31 | Qualified emergency outreach policy review|
|F05|100/500/1000 tasks, zero independent hard violations, infeasible reason and valid fallback.|PASS|guard01 90 static + 36 dynamic validated, unit18 role, infeasibility and zero-budget fallback, browser25 proposal and approval, limits02 | Local acceptance met. Hosted operation tracked under F24|
|F06|Licensed real directed graph, 1000 destinations, one-way, disconnected and route geometry; no invented paths.|PASS|[Roads52](../evidence/roads52.md) and [Integration53](../evidence/integration53.md) public graph, directed XML checks, 1000 destinations, placement failure, detour, clean export | Local road contract only. Synthetic stops, no navigation, absent turn relations cannot be enforced|
|F07|Nine or more in-flight scenarios; current positions, frozen work, urgent feasibility, churn comparison, stale plan rejected.|PASS|[flight38](../evidence/flight38.md) Nine two-worker scenarios, browser offline release, three coalesced changes and guard01 churn comparison|Synthetic in-flight positions. Physical connectivity tracked under F09/F11.|
|F08|Close edge, affected path invalidated, valid alternate or no route; reopen and recompute.|PASS|unit18 scheduled affected Delhi path, both directions excluded, valid replacement, reopening, isolated destination reason and interrupted pause. browser25 impact confirmation | Local acceptance met. One interval at a time, conservative early avoidance|
|F09|Real Android disconnect/reload/reopen/reconnect, duplicate retry after commit, stale conflict retained; no lost confirmed operations; report eviction limitation.|PARTIAL|browser25 ordered dependent requests and duplicate recovery | Physical reopen, eviction and revoked volunteer report resolution|
|F10|1000+ markers, filter/list parity, route and legend, no overflow; licensed tiles and accessible controls.|PARTIAL|delhi28 verified street layer, both volunteer styles, keyboard selection and 1000 marker parity | map39 passed grouped and individual timing and parity locally. Browser53 bundled ODbL roads. Phone parity and accessibility remain|
|F11|Motorola foreground actual fixes, deny/revoke, accuracy/age, no further collection after stop; record latency without coordinates.|PARTIAL|browser25 coarse foreground sharing and permission denial | Physical accuracy, background and battery checks, server revocation under lost connectivity|
|F12|Consented real Telegram send and callback, duplicate and forged callback tests, delivery evidence.|PASS|[telegram21](../evidence/telegram21.md) participant delivery and polling, fixture forgery, duplicate and retry tests | Local provider only. Hosted callbacks remain unverified|
|F14|Real official WhatsApp test message and reply/callback, signature verification, recipient binding, delivery status.|Optional PARTIAL|unit18 challenge, signature, batch and early status fixtures | Official HTTPS host, verified phone and actual delivery/status/buttons|
|F15|Approved EN/HI variants preserve critical numbers/negation/location/time; human review; fallback original.|PARTIAL|English and draft Hindi rehearsal | Fluent reviewer approval of numbers, negation, times and location|
|F16|Phone playback EN/HI, pause/stop/transcript, human comprehension/pronunciation review.|PARTIAL|Desktop speech controls | Motorola voice availability, comprehension and fallback|
|F17|Licensed raster overlay source/date/units/nodata, no live prediction claim; layer toggles and attribution.|PARTIAL|browser25 private verified RP100 overlay | Publisher raw class key and redistribution basis or final private-only distribution review|
|F18|Reproducible seed, hundreds of synthetic households, clock/events/reset, no real sends by default.|PARTIAL|replay40 timed 500-record cold, flood and heatwave simulation, outage, closure and volunteer changes | Qualified scenario calibration and domain review|
|F19|Lost ack after commit, duplicate event, worker kill, queue retry, network loss and stale plan; invariants and recovery measured.|PARTIAL|unit18 failure and retry fixtures | SAM44 cross-container restore passed. Device restart, outage and actual queue redelivery pending|
|F20|Same scenarios and all seeds across baselines; raw metrics, independent validator, runtime/churn tradeoffs and limitations.|PASS|[cold35](../evidence/cold35.md) 360 validated static runs across two local environments, paired dynamic churn and retained timing outliers|Synthetic demand and private graph. AWS latency remains unverified.|
|F21|Real deployed OIDC login; role/object isolation, expired/tampered token, unauthorized mutation and read denied.|PARTIAL|Local role denial and signed fixture | Hosted Cognito expiry, isolation, revocation and key rotation|
|F22|Consent revoke, retention/delete, no secrets/PII in logs or public bundle, encryption configuration verified.|PARTIAL|unit18 response export and deletion, retention on DB access, SSM fixture | Verify complete device and backup purge, hosted encryption, abuse limits and security controls|
|F23|Household/volunteer/coordinator full journeys, 360/1440px, keyboard, accessibility, loading/error/offline, no dead controls.|PARTIAL|browser25 keyboard closure and desktop journeys | Screen reader, focus, loading/error/empty states, phone and hosted journeys|
|F24|Actual AWS source-to-queue-to-store-to-client workflow, retry/DLQ, cloud logs and deployed smoke; emulator not pass.|PARTIAL|limits01 native image and ddb03 conditional pages | Real hosted source and callback lifecycle, planner queue, persistence, retry, DLQ and cloud smoke|
|F25|Approved Terraform plan/apply, second plan no unintended drift, inventory and destroy procedure; cleanup verified when authorized.|PARTIAL|Terraform validation | Reviewed private plan, approval, drift and cleanup evidence|
|F26|Hosted CI lint/typecheck/tests/build, actual OIDC exchange and approved deploy; failing check blocks deploy.|PARTIAL|unit18 promotion rollback fixture | Protected hosted CI/OIDC exchange, authenticated deployment smoke and frontend rollback|
|F27|Unit/property/integration/E2E suite executed, critical paths covered, deterministic replay and regression after fixes.|PARTIAL|unit18, browser25, guard01 | 48 generated route cases, CAP permutations, public grid browser and six viewport checks passed locally. Hosted provider and physical device regression remain|
|F28|Correlation trace, source stale alarm, queue/DLQ metric, redacted audit, controlled replay without duplicate effects.|PARTIAL|Local audit and DLQ alarm configuration | dlq36 replay and channel37 source correlation tested locally. Freshness and duration alarms configured. Hosted traces and alarm validation pending|
|F29|Fresh checkout setup reproducible, docs match actual code, evidence links and limitations, interview guide.|PARTIAL|Guide, demo steps, prior progress and decision records, Export53 | Verify44 offline clone built with 70 passing and zero skips. Independent signed-out setup, final release docs and native licensing pending|

## Historical amendment · channel25

Use the table above for the original gates and [channel25](../evidence/channel25.md) for additional local tests. At channel25, F03 was partial. Receipt26 superseded that finding with local PASS. The main matrix is authoritative. F01/02, F11, F14, F19, F21/22, F24 and F28 remain PARTIAL. Shared CAP, provider, GPS, active erasure and recovery adapters have local evidence only. [jobs23](../evidence/jobs23.md) adds Delhi street geometry to F10 and F23. See delhi28 for later map keyboard and volunteer styling tests. F23 still needs physical and human review. No new hosted PASS.

## Implementation and verification index

Pair this index with the exact expectations, status, run IDs and remaining gates above. Python filenames are under backend and tests. UI refers to frontend/src. Unless explicitly stated, execution evidence is local only. No feature has a deployed AWS result. The only external results claimed here are historical official source retrieval and the authorized local Telegram trial.

|ID|Implementation|Tests or inspections|Evidence update|
|---|---|---|---|
|F01|alerts.py, channel.py, Tools.tsx|test_notices conditional sampling and outage|source02 genuine retrieval, receipt26 fixtures|
|F02|alerts.py, notices.py|test_extended, test_controls, test_notices|channel24, receipt26|
|F03|main.py, providers.py, cloud.py, main.tsx|test_drill flow and reset replay, browser.py, cloud_local.py|receipt26, telegram21|
|F04|drill.py priority, main.tsx|test_drill, browser.py, policy inspection|delhi27, reviewer pending|
|F05|allocation.py, drill.py|test_insertion, test_extended, measure.py|guard01, jobs23|
|F06|roads.py|test_checkpoint, measure.py|roads02, jobs23|
|F07|allocation.py, cloud.py|test_jobs, measure.py, cold_worker.py|paired19, jobs23|
|F08|roads.py, main.py, drill.py|test_checkpoint, test_jobs, browser.py|unit18, browser25, receipt26|
|F09|offline.ts, identity.ts|browser.py, cloud_local.py|receipt26, physical test pending|
|F10|Tools.tsx Roads, main.py street_layer|screens.py, browser.py|delhi27|
|F11|Tools.tsx GPS, main.py, cloud.py|browser.py and cloud_local.py|jobs23, receipt26|
|F12|telegram_trial.py, poll.py, delivery.py, providers.py|test_providers, test_delivery, scripts/verify_trial.py|telegram21 real local, channel25 simulated hosted|
|F14|delivery.py, providers.py, channel.py|test_delivery, test_parameters, cloud_local.py|channel25 fixtures only|
|F15|main.tsx transcripts|browser.py, manual language checklist|receipt26 draft only|
|F16|main.tsx speech controls|screens.py, manual playback checklist|delhi27 visual only|
|F17|hazard.py, Tools.tsx|python -m backend.hazard, browser.py|DECISIONS and receipt26|
|F18|drill.py seed and road_seed, main.py|test_drill, browser.py|receipt26|
|F19|delivery.py, cloud.py, offline.ts|test_delivery, cloud_local.py, browser.py|jobs23, channel25, receipt26|
|F20|allocation.py, scripts/paired.py|measure.py, repeat.py, cold_worker.py|paired19, jobs23|
|F21|identity.ts, cloud.py authenticate|test_controls oidc, cloud_local.py|receipt26 synthetic tokens|
|F22|main.py, channel.py, parameters.py|test_jobs private_subject, test_parameters, cloud_local.py|channel25 active erasure only|
|F23|main.tsx, Tools.tsx|screens.py, browser.py|delhi27|
|F24|cloud.py, channel.py, infra|cloud_local.py, container_trial.py|jobs23, channel25, receipt26|
|F25|infra/*.tf|terraform fmt -check and validate|channel25, no plan or apply|
|F26|.github/workflows, scripts/promote.py|test_release rollback, local workflow commands|channel25, no OIDC exchange|
|F27|tests, .github/workflows|pytest, browser.py and cloud_local.py|receipt26|
|F28|cloud.py batch and channel.py, infra/service.tf|cloud_local.py replay, inspection|jobs23, channel25|
|F29|README, GUIDE, INTERVIEW, SUBMISSION|gate32 clean clone with private roads, public road export verified in Export53|current checkpoint|

## Remaining gates after Integration53

Primary classification counts each of the original 20 once. Dependencies can overlap.

|Gate|Features|Additional dependencies|
|---|---|---|
|A · locally completed|F06 PASS|No remaining wholly local contract identified.|
|B · physical|F09 F10 F11 F16 F19 F23 F27|F16 fluent review, F19 actual queue retry, F23 accessibility and hosted journey, F27 hosted regression.|
|C · independent review|F04 F15 F18 F29|Policy, language, calibration and signed-out clean setup respectively. F29 also needs release review.|
|D · managed environment|F21 F22 F24 F25 F26 F28|Device and backup purge also affect F22. A verification-only Actions run cannot satisfy F26.|
|E · external source or rights|F01 F17|F01 ongoing ingestion, quota basis and permission before reuse. F17 verified product and legend or independently reviewed private distribution boundary.|

F14 remains optional PARTIAL. See [release review](RELEASE53.md).
