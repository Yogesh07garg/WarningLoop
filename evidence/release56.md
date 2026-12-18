# Release 56 · 18 December 2026

Windows, Python 3.12.10, Edge. Baseline fdb5f0c. Changes dc67037 and dcd7e4d. [Original feature contracts](../docs/CLOSURE.md) unchanged. Run labels below identify local logs under .local. Screenshots under evidence/private stay private.

## Browser56 and Source56

- Run python -m tests.browser against the standard frontend build. Desktop receipt reached the coordinator in 1.169 s. Receipt left assistance open. Covered speech callback replay and stop, service interruption and retry, session expiry, tab replacement, offline reload, ordered sync, lost HTTP 200 with same-key recovery, conflict retention, redaction, logout and role separation. GPS was emulated. A failed stop now reports uncertainty. Tested denied and revoked permission. Local private flood polygons toggled. No public flood asset or new distribution claim.
- Keyboard selection and list parity passed for 1,000 markers. Filtered and grouped counts agreed. The Hindi draft and transcript were visible. A simulated 503 on the official preview followed by an empty response showed separate outage and empty states. The preview now bounds waits to 30 seconds and suppresses duplicate clicks during a check.
- Run python -m tests.public_browser --source for Source56. The standard browser sampled CAP link 4 of 100 at Unix 1797569506.145048. HTTP 200 and 304, digest c816f05f44acf5e3530541467b9b698b7d65abdba546762098b918379843c970. No activation. Sample availability establishes neither a quota nor reuse rights. SAM keeps external feeds off.

## SAM56 and Restore56

Final SAM56c at dcd7e4d repeated the full browser journey successfully after the transport fix. See .local/sam56c.log lines 112–121 and evidence/private/sam-8093-20261218-102748-43000-*.png. Both widths passed for all three roles through closure, reapproval and H-001 handoff. tests/test_sam_web.py separately injected malformed responses, 503 and 403 before successful backup access. Diagnostic IDs are local. No hosted trace claim.

Run pwsh -NoProfile -File scripts/sam-web.ps1 -Alternate -Rehearse. SAM56 and SAM56b used separate internal networks and disposable databases. SAM56b included the content-based cache key. Both exercised empty volunteer, denial, Delhi cold wave, offline Blankets through reload, receipt, approval, map spacing, accessible names and page width at 360 and 1440. Closing 7100760227 / 9873623192 cleared approval. H-001 changed from 1,042 to 1,198 m. V2 took over after V1 withdrew. Test dialogs auto-accepted. A person must review the safety conditions before approving manually.

Restore56 used scripts/local-trial.ps1. Request 17a19877-2cd9-4b0a-86f5-0d60e431a4f8 ran 500 synthetic households, lease expiry and repeated worker deliveries. Independent validation at revisions 5 and 8 reported 16 primary stops each. Request f2e68e94-bffb-4752-9ae8-7692a3fb70ff restored revision 8 in a second container. Local images were already installed. Synthetic auth and direct worker calls leave hosted identity, queue, alarms and deployment unverified.

## Export56 and Scan56

Fresh56 used a second git archive at dcd7e4d, Python 3.12.10, a new virtual environment and uv pip sync requirements.txt. All 57 installed packages were compatible. python -m pytest -q -p no:cacheprovider tests passed 78 in 35.44 seconds. Two import-time Boolean inversion deprecation warnings and one Starlette warning. This was a local clean environment on the same machine.

- Export56 used git archive dc67037, npm ci, frontend build and tests.public_browser with the existing Python environment. All roles and the road placement error passed. The bundled Delhi hash matched [the data notice](../data/README.md). A temporary index-only edit changed the generated service worker key. Restoring the bytes restored the key. The frontend produced THIRD-PARTY.txt. Keep it with any distributed build. Exclude wheels, images and restricted inputs. See [attribution](../docs/ATTRIBUTION.md).
- Unit56 passed 77 tests locally and in that archive. The archive had a pytest cache permission warning. Unit56b passed 78 with the new adapter test and cache provider disabled. Starlette warns about TestClient's httpx integration. Ruff, backend mypy, polling, Prettier, TypeScript and Vite passed. Build emitted Lucide directive warnings. The original environment lacked pip. uv pip check passed with a workspace cache after default cache access failed.
- npm audit and pip-audit 2.9.0 --no-deps --disable-pip -r requirements.txt reported no known vulnerabilities. This checks listed Python pins and the frontend dependency tree. Container, CLI and OS security are outside that result. Python requirements pin versions without artifact hashes. Verification Actions are read-only and include dependency compatibility, road digest and notice checks. Hosted execution awaits authorization.
- Scan56b at dcd7e4d examined 78 commits, 630 blobs and 224 tracked files with scripts/public_scan.py. Expected nonzero exit. Historical email and 17 historical evidence paths only. The historical directory references reveal local account and environment metadata. No additional sensitive material identified in reviewed paths. Pattern checks can miss secrets. [History decision](../docs/DECISIONS.md).
- scripts/cold_report.py rechecked both archived matrices. No timing campaign, benchmark edits or Telegram activity. Keep the 360 matrix runs and [nine in-flight cases](flight38.md) distinct.

## Remaining evidence

Follow [Motorola](../docs/MOTOROLA.md) on the final build and [independent review tasks](../docs/READY54.md). Preserve failure observations. Keep GPS local. Record times and outcomes without coordinates. Test a manual approval by declining the first confirmation, checking capacity, route, cutoff and open request, then approving only after review. No live dispatch. Obtain source and distribution permissions before expanding use. A public release needs separate historical email and publication decisions, hosted verification and a signed-out reproduction.
