# Motorola · remaining checks only

[Completed observations](../evidence/motorola55.md). Use fresh synthetic PhoneTrial state, separate from SAM. Preserve existing evidence and any pending work. Use the same trusted laptop and Wi-Fi. Close old localhost tabs after reviewing existing conflicts. Stop the previous 8091 server with Ctrl+C in its own terminal. From the project root in PowerShell:

~~~powershell
git rev-parse --short HEAD
npm.cmd --prefix frontend run build
pwsh -NoProfile -File scripts/start.ps1 -PhoneTrial
~~~

Leave that terminal running. In a second PowerShell window in the official platform-tools directory, use Developer options → Wireless debugging. If already paired skip the first command. Pairing uses the temporary port under Pair device with pairing code. Enter the code privately at the prompt. Connect uses the main Wireless debugging IP address and port.

~~~powershell
.\adb.exe pair (Read-Host 'Pairing IP:port')
.\adb.exe connect (Read-Host 'Connection IP:port')
.\adb.exe reverse tcp:8091 tcp:8091
~~~

Open http://localhost:8091/ on PC Coordinator and phone Household. Check for the new reopening hint. If missing, close all tabs for this origin and reopen online after the worker updates. Keep storage intact. Disconnect with `.\adb.exe reverse --remove tcp:8091`. Restore with `.\adb.exe reverse tcp:8091 tcp:8091`. Repeat connect first if wireless debugging dropped.

1. **Worker and speech.** In desktop Chrome chrome://inspect/#devices inspect the phone tab. Application → Service Workers should show activated, scope /. In Console check `window.isSecureContext && !!navigator.serviceWorker.controller` before and after reload. If inspection is unavailable mark unverified. In both languages listen through the warning, pause mid-sentence, Resume and Stop. Expect the same sentence to restart audibly and Stop to silence it. Check transcript, severity, place, numbers and negation, language switching and offline voice availability. Record start delay, missing voices or confusing words. Fluent review remains separate.
2. **Reopen.** Disconnect forwarding, wait for a failed inbox check, expect interrupted even on Wi-Fi. Queue one Blankets request for the visit below. Reload, check pending, close Chrome and reopen the same URL offline. Expect a stale scoped view if the tab survives, otherwise shell and reconnect guidance without private records or raw errors. Restore forwarding, retry or reselect Household. Expect saved and one Blankets request. Leave the server running. Note any PHONE DRILL lines incidentally visible. No duplicate or clock-conflict rerun needed.
3. **Volunteer.** On the PC choose Plan volunteer visits. Check safety and capacity before choosing Review and approve assignments. Phone Exit role → Volunteer. Allow local GPS check → deny, then allow via Chrome site permissions and try again. Record only fix latency, accuracy band, age and battery change. Stop GPS, restart and background, return and restart, revoke while active. Each stop should clear the fix and halt updates. Never share a fix. Disconnect forwarding. Check cached approval warning and disabled Start visit. Queue Reached for a simulated previous contact. After independently confirming simulated work stopped and return to the previous endpoint, PC Release offline volunteer 01. Restore forwarding and retry. Expect retained conflict, no stale start, assignment or completion. Review both views before discarding only this test conflict.
4. **Scale and accessibility.** After reconciliation PC select Delhi / 1,000 households. Phone Coordinator → Show individual markers, compare list and marker counts for All and Outstanding. Pan, select, Fit map, Plan volunteer visits, inspect route and credit. Record first interaction delay, stalls, TalkBack order, focus, landscape and 200% text overflow across roles.

Record build, Android/Chrome versions, expected vs observed, elapsed times and PASS / FAIL / UNVERIFIED privately. Omit device identifiers and coordinates. Remove forwarding, run `.\adb.exe disconnect` if this is the only wireless device, forget the PC, disable debugging and stop PhoneTrial with Ctrl+C.
