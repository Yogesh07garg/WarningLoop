# Participant checklist · only external steps

Student verification is participant-confirmed complete. No repeat verification requested. Interview selection is discretionary. Keep IDs, proofs, codes, exact locations, contact details and secrets out of chat, recordings and Git. Use a consenting adult test recipient and synthetic households only.

|When|Action|Expected evidence|Your time and cost|
|---|---|---|---|
|Completed, do not repeat|On Telegram, open the verified [BotFather](https://core.telegram.org/bots/tutorial), use /newbot, choose a name and username, and open the resulting bot from your own account. Tap Start. Keep the token in a local password manager.|Bot exists and an inbound start is visible. Report readiness only.|5–10 minutes. No paid broadcasts.|
|When phone available|Use the USB procedure below on the Motorola. Test one household and one volunteer. Record pass/failure, Android and Chrome versions, timestamps and latency without location or identifiers.|Physical-device evidence separate from Edge.|15–25 minutes. No paid service.|
|Before authoritative use|Have a fluent reviewer compare EN/HI transcript and playback for place, time, numbers and negation. Only source-provided original safety text may be displayed without translated-template approval. Have a qualified coordinator review priority weights.|Explicit sign-off or corrections. No automated safety translation.|10–20 minutes with a volunteer reviewer. No spending authorized.|

## Execution order after exams

1. Billing and Mumbai quota checks received. No Meta action or Telegram repeat. Confirm judging dates. Do not authorize provisioning while the cost gate is open.
2. Check GitHub administrator access, required checks on main and two independently approved deployment environments. Keep the candidate private.
3. Perform the Motorola procedure below. Record the exact OS, browser, build and failing steps.
4. A fluent EN/HI reviewer should read and listen to both transcripts independently, repeat the place, time, numeric values and each negation, flag pronunciation changes and sign or reject the exact build. An emergency outreach coordinator experienced in cold-weather welfare visits should assess winter-v1 separately. Score the same unacknowledged case with heating missing versus limited (+20), mobility limited (+40), urgent cutoff at exactly 30 min (+20), then acknowledged with outstanding help (+100). Base 10. Unknowns contribute zero and require review. Deadlines are synthetic inputs. Record unsafe orderings, exclusions, corrections and dated sign-off. No implied participant qualification.
5. After hosted acceptance and release permission, record the [165-second script](SUBMISSION.md), check the repository and video signed out, verify captions, credits and duration, then request explicit submission authorization.

## Private Android rehearsal

Use scripts/start.ps1 in a clean terminal with no provider credentials. It now uses rehearsal.db. Keep warning.db untouched. With adb installed run scripts/android.ps1 in a second terminal to record private manual observations. Use either adb or Chrome forwarding. Never activate both on the same port.

For the offline step, queue two distinct requests before reloading. Verify both survive a tab reopen and synchronize once in order. Interrupt the response after server commit if possible, then verify one effect on retry. Mark that case unverified if the interruption cannot be demonstrated. After reconnect, test TalkBack reading order, focus after sync errors, large text and landscape. Check Hindi and English speech against the transcript with a fluent listener. Leave unobserved checks as U.

1. On a trusted PC, use only the localhost server from scripts/start.ps1. Verify the phone and PC are under your control. Enable Developer options on Android by tapping Build number seven times, enable USB debugging, connect by data cable and accept the fingerprint for this PC only.
2. In desktop Chrome open chrome://inspect/#devices. Enable USB device discovery. Under Port forwarding add device port 8091 and target localhost:8091, enable forwarding, then open http://localhost:8091/ on the phone. [Chrome USB forwarding](https://developer.chrome.com/docs/devtools/remote-debugging/local-server). An alternative with installed Android platform tools is adb reverse tcp:8091 tcp:8091. Never bind to 0.0.0.0 or publish a tunnel. A plain HTTP LAN address is unsuitable for this secure-context test.
3. Inspect the phone tab from Chrome. Confirm window.isSecureContext and navigator.serviceWorker.controller after one reload. Check install or Add to Home screen if offered. No installation claim until observed.
4. Open household. Check the drill badge and transcript in both languages, listen, pause, resume and stop. Disconnect forwarding or unplug USB, then submit one request, reload and reopen. Confirm the pending badge and no server success. Reconnect USB, restore forwarding, re-enter the same role if needed and verify one operation. Repeat with a coordinator change while disconnected. Require a retained conflict and deliberate resolution.
5. Approve a synthetic route from desktop. In volunteer view deny GPS, then allow it in site settings. Verify visible accuracy, observation time and stop. Revoke permission while active and background the tab. Verify no continued collection. Test offline contact reporting. Do not log coordinates.
6. While offline queue a contact for an approved stop. On desktop revoke or replace the assignment before reconnecting. Expect conflict and no stale completion. Verify no additional contact after retry. If the build cannot revoke, record U. End forwarding and revoke USB debugging authorization.
7. Remove forwarding, disable USB debugging and revoke the PC authorization. Clear site data only after pending work is reconciled.

## Local inbound validation

Use a dedicated test bot only. Polling consumes updates. Do not run while any other consumer is active. Get authorization for the channel, recipient and labelled exercise before a real test. The [Telegram API](https://core.telegram.org/bots/api#getupdates) makes webhook and polling modes exclusive. In a fresh PowerShell 7 window from the repo root, set the environment before starting the server. The token stays in process memory and inherited child environments. Never save it to history or screenshots.

~~~powershell
$env:TELEGRAM_MODE = 'poll'
$env:TELEGRAM_BOT_TOKEN = Read-Host -MaskInput 'Dedicated test bot token'
try {
  .venv\Scripts\python -m backend.poll
} finally {
  Remove-Item Env:TELEGRAM_BOT_TOKEN
}
~~~

This reads one batch without sending messages. Repeat after an approved test message and private button response. Only a previously bound, unexpired callback can record a response. A configured TELEGRAM_WEBHOOK_SECRET or active remote webhook prevents polling. Do not delete a webhook automatically. The offset advances locally in the same transaction as the result. The next poll confirms the previous offset at Telegram. Stop on unknown state.

For webhook-only testing use a separate clean process. Set TELEGRAM_MODE to webhook and TELEGRAM_WEBHOOK_SECRET with Read-Host -MaskInput. For Meta set WHATSAPP_APP_SECRET the same way and set WHATSAPP_VERIFY_TOKEN with a separate random challenge value. Keep all credentials off the command line. No callback host, real recipient or send is approved here.
## Local one-message trial

Historical procedure only. The participant completed [telegram21](../evidence/telegram21.md). No resend or token needed. Keep warning.db private and avoid opening it through the app because normal retention removes expired bindings.

Use a dedicated empty Telegram bot and your own consenting private chat. In the project root with the local server running, ensure household zero has a pending receipt and the bot has no webhook or competing poller. Do not reset a drill just to resend. In a second private PowerShell terminal run

~~~powershell
$env:TELEGRAM_MODE="poll"
.venv\Scripts\python -m backend.telegram_trial
~~~

Enter the token at the hidden prompt and verify the username against BotFather. Send the displayed /start challenge to that bot yourself. Only after explicit consent and authorization, type SEND ONE DRILL. Press Request Blankets and Confirm drill receipt separately within 15 minutes, then press the same button again. Expect recorded, recorded and duplicate. Verify open assistance and receipt separately in the coordinator view. Stop using Ctrl+C. Provider acceptance alone proves no receipt. Inspect local warning.db outbox state and bindings.used with reply_actions, never publish the database. On UNKNOWN stop and reconcile manually. No token file required.


For Android run npm.cmd --prefix frontend run build then .\scripts\start.ps1. With platform tools run .\scripts\android.ps1 in another terminal, or use the Chrome procedure above. The script records only manual observations under ignored evidence/private. For duplicate retry disconnect immediately after submitting and verify one logical result on reconnect. Test TalkBack labels, focus sequence, 200% text and reachability. Do not mark a retry proven without observing the retry.

## Current participant sequence

1. No further Telegram action. The existing private trial was verified read-only. Never post the token, transcript identifiers or database.
2. When available, combine the Android checklist above with a fluent English/Hindi listener. Record observations privately and request independent coordinator review of priority weights. Do not press provider buttons as part of the device rehearsal.
3. Before a separate deployment decision confirm event check-in, any submission-form uptime requirement and any unresolved payment fees. The [approval review](APPROVAL.md) remains on hold. Repository publication, video upload and submission each require authorization.
