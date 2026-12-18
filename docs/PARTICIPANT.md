# Current release · use the [single Motorola checklist](MOTOROLA.md) and [recording script](SUBMISSION.md). No hosted rollout or Telegram repeat.

The following earlier procedures are reference material only.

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
5. After choosing the verified local path or obtaining hosted acceptance and release permission, record the [165-second script](SUBMISSION.md), check the repository and video signed out, verify captions, credits and duration, then request explicit submission authorization.

## Private Android rehearsal · one Motorola session

Use a trusted PC with no provider credentials. Resolve existing queued changes before using a fresh browser profile or clearing old localhost data. This run creates an isolated private database. Start in PowerShell from the project root.

~~~powershell
npm.cmd --prefix frontend run build
.\scripts\start.ps1 -PhoneTrial
~~~

1. On a trusted PC, use only the localhost server from scripts/start.ps1. Verify the phone and PC are under your control. Enable Developer options on Android by tapping Build number seven times, enable USB debugging, connect by data cable and accept the fingerprint for this PC only.
2. In desktop Chrome open chrome://inspect/#devices. Enable USB device discovery. Under Port forwarding add device port 8091 and target localhost:8091, enable forwarding, then open http://localhost:8091/ on the phone. [Chrome USB forwarding](https://developer.chrome.com/docs/devtools/remote-debugging/local-server). An alternative with installed Android platform tools is adb reverse tcp:8091 tcp:8091. Never bind to 0.0.0.0 or publish a tunnel. A plain HTTP LAN address is unsuitable for this secure-context test.
With adb installed, use .\scripts\android.ps1 in another terminal instead of configuring Chrome forwarding manually. Use only one forwarding method. To simulate offline without breaking USB, use the inspected phone tab's Network dropdown, Offline, then No throttling. Verify the offline badge. If inspection stops on closing the tab, disable forwarding instead and restore it on reconnect. For adb use adb reverse --remove tcp:8091 then adb reverse tcp:8091 tcp:8091. Keep the server running throughout.

3. Open desktop Coordinator and phone Household at http://localhost:8091/. Check secure context and service worker control after one reload. Record versions and install availability. Check English and Hindi transcripts, Listen, pause, resume, stop and transcript fallback if a voice is missing. Check TalkBack focus, 200% text and landscape. Never save locations.
4. Disconnect. Request Blankets then confirm receipt. Reload, close and reopen the tab while disconnected. Check pending work or cached shell and record any sign-in limitation. Restore forwarding and the same role. The test server replaces one committed success with 503. Expect two console messages showing injection and same-key retry, exactly one open Blankets request, receipt confirmed and no pending actions. This is fault injection, not a measured network failure.
5. Go offline again. Queue Warm clothing. On desktop advance five minutes, then reconnect. Verify a retained conflict after reload and discard only this test conflict after checking desktop. Exit role. Have the coordinator build, review and approve a proposal.
6. Enter Volunteer on the phone. Deny GPS, grant in site settings, check visible accuracy and age, stop, grant again and revoke while active. Background the tab. Verify collection stops. Disconnect and queue a previous contact. On desktop confirm the simulated volunteer has stopped and select Release offline volunteer 01. Reconnect and verify conflict, no stale completion and no authority to start. Review before discarding. Record P/F/U per observed step, never assume success.
7. Last, after resolving queues, select Delhi / 1,000 households on the laptop in the private build. Open Coordinator on the phone. Time the reset and first interaction. Toggle Show individual markers, compare count with list then filter and compare again. Pan, select a point and check legend, attribution, route after Build proposal and no horizontal overflow. Record load time, stalls and failures. Mark unavailable if the private asset is absent. Avoid recording personal coordinates or restricted assets.
8. Stop forwarding, revoke USB authorization, disable debugging and stop the server. Retain only private redacted observations. Do not test Telegram or WhatsApp.

### Reviewer card for the same session

Use the initial Lucknow grid before Delhi reset. Read then listen without looking. Repeat hazard, city, receipt, assistance and the negation. Record language, voice, misunderstood words, corrections and dated approve/reject per language. Check missing audio leaves readable text. The current message has no time or number. Mark those checks untested. For a separate comprehension probe use “Exercise only. At 18:30 check 2 blankets. Do not dispatch.” / “केवल अभ्यास। 18:30 बजे 2 कंबल जाँचें। किसी को न भेजें।” This probe is outside the app and cannot establish product approval.

* Synthetic drill. Severe cold wave in Lucknow. Confirm receipt or request assistance. No emergency services will be sent.
* यह एक अभ्यास है। लखनऊ में भीषण शीत लहर का अभ्यास। संदेश मिलने की पुष्टि करें या सहायता माँगें। कोई आपातकालीन सेवा नहीं भेजी जाएगी।

Flag any loss of severity in the Hindi draft. For each retry record queued, reconnect and settled times, count and both console markers. Note battery before/after foreground GPS, fix latency, accuracy, age, stop and last update time. Mark eviction risk even on successful reopen. Never force-clear storage containing pending work. Keep observations under evidence/private. One session, about 20–30 minutes.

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


For Android run npm.cmd --prefix frontend run build then .\scripts\start.ps1 -PhoneTrial. With platform tools run .\scripts\android.ps1 in another terminal, or use the Chrome procedure above. The script records only manual observations under ignored evidence/private. Use the single injected 503 described above. Test TalkBack labels, focus sequence, 200% text and reachability. Do not mark a retry proven without observing the retry.

## Current participant sequence

1. No further Telegram action. The existing private trial was verified read-only. Never post the token, transcript identifiers or database.
2. When available, combine the Android checklist above with a fluent English/Hindi listener. Record observations privately and request independent coordinator review of priority weights. Do not press provider buttons as part of the device rehearsal.
3. Before a separate deployment decision confirm event check-in, any submission-form uptime requirement and any unresolved payment fees. The [approval review](APPROVAL.md) remains on hold. Repository publication, video upload and submission each require authorization.
