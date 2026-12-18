# Release55 · 18 December 2026 · Windows Edge

[Motorola55](motorola55.md) is physical SQLite evidence. All tests below were desktop runs. The original [acceptance matrix](../docs/CLOSURE.md) stays unchanged.

## Recovery55 · 31256ac

Run `.venv/Scripts/python -m tests.browser`. The first attempt used an implicitly owned Playwright context that could not create a replacement tab. The explicit-context retest passed (.local/browser55b.log). Simulated speech callbacks verified sentence restart, stale callback rejection, waiting for start, Stop and Hindi error fallback. No audible playback claim. A blocked inbox with navigator online showed interruption, manual retry recovered. A queued request survived offline reload, simulated local deadline expiry and tab replacement. A new offline tab exposed only the shell. Volunteer did not display household pending work. Logout cleared the token and Household recovered the request online. No persistent credential added. Old sessions without expiry require re-entry. Eviction can erase site data.

Desktop stale conflict retained, dropped 200 retried with same key, expired queue content redacted, offline volunteer Start blocked and released work absent on reconnect. GPS events emulated. Keyboard and filtered 1,000-marker checks passed.

poll.ts intentionally suspends hidden or offline tabs, idles after two minutes and caps automatic updates at 15 minutes from page load. Interact after idle, reload at cap. The old coordinator message conflated a pause with interruption. A particular laptop outage cannot be diagnosed from that label. No browser event is guaranteed when forwarding alone disappears. Active inbox polls normally every two seconds, with 10 s read and 12 s queued-write timeouts and backoff capped at 60 s. An online event during a poll schedules a follow-up. Retry connection checks the server. A last successful check can remain visible until the next failure.

## SAM55 · launcher 8d1efb2

SAM54 had navigation before readiness and a reconnect timeout despite a committed write. The precise earlier timeout cause remains unknown. First default launch attempt here found wl52 already present. Both default ports were occupied. Existing processes were left running. The launcher now checks listeners before building, isolates the network per run, probes initialization and supports a separate UI and port pair. The automated browser waits for host startup. Fresh `pwsh -NoProfile -File scripts/sam-web.ps1 -Alternate -Rehearse` passed on 8093/3053 with a disposable local table. Private .local/alternate55.log and .local/sam-8093.err.log, screenshots evidence/private/rehearsal55-*. One clean alternate success. No guarantee against future stalls.

- Delhi reset f8c98b2b-06c9-4277-9c66-caf85b08a4ad revision 2. Offline help survived reload and reconnected d371579c-9c7b-4dff-93db-69d51193c5b4 revision 3. Receipt ce789cfc-25dd-4c78-9012-0625edcec075 revision 4 left Blankets open.
- Approval d4e4c909-829c-488a-bd7f-456824802740 revision 6. Ice 02a5f67c-ca3c-4916-8e1f-f1c725ca95f2 cleared approval and affected H-001 and H-028. Eight stops both times, first leg 1042 to 1198 m.
- V2 enabled, approved, V1 withdrew 24f38f33-d38b-4f43-aa51-3680504ff219 revision 14. Final approval b769994a-fa34-4c92-986b-216fbf4e3251 revision 15. V2 showed H-001. Exercise confirmations automated. Simulated identity and queue, direct worker, no managed AWS. Rehearsal stopped its own processes and network. [Recording](../docs/SUBMISSION.md) uses manual human review.

## Layout55 and regression

Edge sandbox launch failed. Isolated desktop rerun local55 passed. Review found touching map controls. After spacing-only follow-up 0561aa4, `.venv/Scripts/python -m tests.screens layout55` passed all three roles at 360, 390, 1280, 1366 and 1440 px. Checked page width, control names, map control height and spacing, closure and V2 handoff. Screenshots evidence/private/layout55-*. SAM55 preceded this spacing change. Exact participant button examples unknown.

77 pytest passed (.local/pytest55.log, Starlette deprecation warning). Ruff, workflow mypy on 17 backend files, Node polling, frontend Prettier and TypeScript/Vite build passed with Lucide directive warnings. Registry audit initially blocked by sandbox DNS, retry reported zero known vulnerabilities. Commands in .github/workflows/checks.yml. Hosted verification pending. [Privacy plan](../docs/PRIVACY55.md) requires separate approval. The verifier has only been linted and its input inventory checked against original history. No candidate created.
