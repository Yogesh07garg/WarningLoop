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
