# Progress
17 Dec 2026 IST. Opening verified. No prior Git history. Phase A in progress. Ledger covers F01–30. Next local drill integration.

## local01 handoff
17 December 2026 around 08:51 IST. About 87 hours until close. Core synthetic drill slice runs on loopback. [Results](../evidence/local01.txt). Open three tabs, request Blankets as household then confirm receipt. Build proposal and review safety as coordinator. Report contact as volunteer. Check outstanding help as coordinator. No actual dispatch. Use only local synthetic identities. Single shared database and role selector unsuitable for hosting.

From the root in PowerShell with Python 3.12, uv, Node 24 and Edge installed
~~~powershell
uv venv --python 3.12
uv pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run lint
npm --prefix frontend run build
.venv\Scripts\ruff check backend tests
.venv\Scripts\mypy --ignore-missing-imports backend
.venv\Scripts\python -m pytest -p no:cacheprovider -q tests
.venv\Scripts\python -m tests.browser
.\scripts\start.ps1
~~~
Open http://127.0.0.1:8091. Do not expose to network. First uv cache write denied in sandbox, approved install succeeded. Initial browser launch blocked by sandbox, then ambiguous receipt selector on retry. Fixed with button role. Ruff reported dict construction, imports, header defaults and pairwise findings, corrected and retested. Prettier and build succeeded with lucide module directive warnings. Starlette test transport deprecation outstanding.

Next implement CAP source and revision lifecycle F01–02 and connect targeting to activation. Replace grid with licensed directed data, independent multi-volunteer solver checks and frozen work. Continue ledger including offline, external and deployment gates. No hosted or phone evidence. Current evidence covers synthetic interaction only.
## roads01 and source01
17 Dec 2026 IST Windows Python 3.12. Run .venv\Scripts\python -m tests.measure from the root. Raw evidence in evidence/roads01.jsonl. F05–08 and F20 use backend/roads.py, allocation.py, drill.py and tests/measure.py. 45 grid schedules, 18 residual schedules across nine snapshots and five road schedules independently replayed. All passed schedule checks. Grid comparisons use seeds 17/42/91. Shared warm distance cache makes elapsed times order-dependent. Synthetic pending tasks, modeled visits only. Open help counts as urgent. CP-SAT combines candidate tours, no global optimum claim. Single worker in UI. Solver time cap excludes generation and validation. Missed urgent work requires review.
Delhi importer reads only original OSM XML verified by SHA-256, never practice implementation or derived lab graphs. © OpenStreetMap contributors https://www.openstreetmap.org/copyright ODbL 1.0. Downloaded Dec 8 via Overpass. Original input available locally only. WARNINGLOOP_OSM may point to identical bytes. 20 km/h assumption capped by lower numeric limit. Missing turn relations, barriers, real traffic and actual road safety. Closures persist until reopened.
F01–02 backend/alerts.py and tests/test_extended.py. python -m backend.alerts. Initial sandbox ConnectError, approved public read returned two HTTP 200s in evidence/source01.txt. Dense Fog, Moderate, expired 09:00 IST, unknown prior reference. Preview only. Five minute local cooldown, conditional fetch if validators supplied. No redistribution of source payloads. Terms, repeat observation and source rights remain pending.

## browser05 and infra01
17 Dec 2026 09:20 IST. Backend db77733, Windows Edge local. Run the local01 checks after build. F09/19 tests/browser.py uses offline, reload, reconnect, stale write and dropped post-commit response. F10/11/16/23 frontend/src/Tools.tsx and main.tsx, frontend/cache.mjs and src/offline.ts. browser02 encoding failure, browser03 360px overflow fixed by wrapping controls. browser04 passed including Delhi map. [browser05](../evidence/browser05.txt) adds retry verification. Role-scoped IndexedDB only for synthetic data. Foreground synchronization requires Web Locks and a valid local session. Browser eviction can lose pending operations. No actual GPS or audio hardware validation.
F25 infra01 terraform -chdir=infra init -backend=false followed by validate succeeded on Terraform 1.15.9 after DNS retry with network permission. Only DynamoDB and SQS/DLQ configuration. No apply, no plan, no cloud evidence. F26 .github/workflows/checks.yml local contracts workflow prepared, hosted run and OIDC deploy pending.

## unit02 and browser06
17 Dec 2026 09:25 IST. Same Windows host and commands as local01, with mypy --check-untyped-defs --ignore-missing-imports backend. Stronger type check initially found a missing dictionary annotation in alerts.py. Fixed. [Nine backend tests](../evidence/unit02.txt) passed, Ruff clean. npm audit found zero reported vulnerabilities. [Edge regression](../evidence/browser06.txt) passed benchmark display and Hindi draft plus browser05 coverage. F01 second read [source02](../evidence/source02.txt) returned HTTP 304 for unchanged CAP, one history record. This says nothing about warning validity. Public preview remains read-only. F12/14 backend/providers.py and tests/test_providers.py cover consent gate, message construction, authentication, recipient binding, duplicate handling and stale version guard in code. Only synthetic callback tests, no send or provider verification. F15 frontend/src/main.tsx Hindi exercise text awaits human review. F22/28 backend/main.py restricts hosts and cache behavior and exposes coordinator action history, no comprehensive security validation. F20 frontend/src/Evidence.tsx displays raw measurements. [Summary](BENCHMARKS.md).
