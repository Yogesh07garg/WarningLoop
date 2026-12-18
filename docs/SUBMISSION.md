# WarningLoop · 165-second recording

“I got the warning. I still need blankets. If our dashboard only counts receipts, this family disappears.”

WarningLoop keeps requests visible after receipt. Coordinators see why households rank highly, who remains unassigned and what must change when a road closes. A separate validator checks schedules before approval. [Unified local demonstration](../evidence/integration53.md) with [attributed Delhi roads](../data/README.md). No real dispatch.

~~~mermaid
flowchart LR
 A[Browser + offline queue] --> B[SAM Local Lambda]
 B <--> C[DynamoDB Local]
 B --> D[Tour selection]
 D --> E[Independent validation]
 E --> F{Coordinator approval}
 F --> G[Volunteer stops]
 G -->|Withdrawal or closure| B
~~~

## Recording setup

From a clean browser profile, with Docker Desktop and the [local dependencies](../evidence/integration53.md) ready, run `pwsh -NoProfile -File scripts/sam-web.ps1 -Alternate`. Wait for Uvicorn on http://127.0.0.1:8093/ and the SAM LOCAL label. Keep one server throughout. Use fresh Coordinator, Household and Volunteer tabs. Pick Delhi before opening Household. Use DevTools Offline on Household alone, reload the controlled tab, then restore No throttling. Wait for Open requests before confirming. If needed use Retry connection and check saved state before another click. Return to each role before filming to refresh it. Reload after 15 minutes. Never film an unverified or paused route as current.

Record short clips without concurrent tests. Keep synthetic labels and OSM attribution visible. Use only cropped invocation IDs and revisions from .local/sam-8093.err.log, never private diagnostics. Open Volunteer 02 only after enabling it. End with Ctrl+C in the recording terminal. The automated -Rehearse option uses and stops its own disposable session. Omit it when filming.

## Recording plan

Hold H-001 in the same screen position across cuts. Zoom once into “Receipt confirmed” and “Open requests · Blankets”, then match-cut to the first queue row. Show the approval prompt after validation. Cut between the actual before and after distances with the map at matching scale. Hold the V2 stop long enough to read. For AWS, show one cropped invocation and a fresh read of the same revision, hiding headers and credentials. Keep “Synthetic drill” pinned throughout. Caption the independent schedule check as software validation.

Use short pre-recorded clips with captions, including pauses for labels. Keep the synthetic badge and OSM credit visible. Crop personal details, URLs containing tokens and desktop chrome. Use this opening verbatim, then read the lines below. Show only aggregated provider evidence. Do not replay any real send.

|Seconds|Picture and caption|Voice|
|---|---|---|
|0–12|H-001 receipt and open request together|Read the opening above.|
|12–27|[Telegram21](../evidence/telegram21.md) counts, then choose Delhi road drill on 8092|We tested a real Telegram message with one consenting participant. The two replies were recorded separately. Now follow a synthetic household through a cold night in Delhi.|
|27–48|Household offline, Request help, reload, reconnect, Confirm receipt. Show both states.|The connection drops. I request blankets and reload. The request is still here. When service returns it syncs. I can confirm the warning, and the coordinator still sees that I need help. Neither reply proves I’m safe.|
|48–69|H-001 priority breakdown, unresolved totals, build proposal, independent checks, safety review and approval|One volunteer can’t reach everyone. The coordinator can inspect each priority and see who was left out. The planner weighs deadlines and capacity. A second check replays travel, visits and the return trip. I review the risks before approving.|
|69–98|Delhi map, first leg, immediate ten-minute Ice closure, affected stops, rebuild. Enable V2, approve, withdraw V1, review again and approve. Show V2 H-001.|Ice blocks the road to two visits. Approval clears. The first leg grows from just over a kilometre to nearly twelve hundred metres. Now a second volunteer joins and the first withdraws. After another review, volunteer two sees the blanket visit. The family stays on the list until help is recorded.|
|98–115|Diagram, cropped recording request IDs, SAM52 restore evidence|These browser actions ran through AWS SAM locally. A second Lambda container read back the receipt and open request from DynamoDB Local. We simulated identity and queue delivery. There was no managed deployment.|
|115–132|Caption Desktop Edge · SQLite fault injection. Replace with a Motorola clip only after matching physical evidence.|What if the server saved the request but the response disappeared? In a separate desktop test, the browser retried the same operation without duplicating it. Outdated changes stayed visible for review.|
|132–153|[Roads52](../evidence/roads52.md) · 500 households, 12 volunteers, one seed. Nearest 103, priority 33, solver 33. Label historical 360 runs separately if shown.|In one simulated five-hundred-household run, nearest-first missed a hundred and three high-priority households. Priority-first and our solver both missed thirty-three. That tie matters. Even a valid schedule can leave families waiting. Coordinators need to know exactly who.|
|153–165|H-001, © OpenStreetMap contributors · ODbL, synthetic drill|Receipt is only the first step. Who still needs a visit? ChatGPT supervised the work. OpenAI Codex helped implement, test and document it.|

Optional 115–132 s replacement using the [redacted observations](../evidence/motorola55.md). Caption “Motorola · Lucknow · SQLite · participant report”. Say “Offline edits survived reload. After reopening Chrome I had to reconnect and select Household again. Receipts rose from 56 to 57, one blanket request stayed open, and a later stale edit stayed in conflict.” Do not illustrate this with SAM footage or imply a verified phone retry, audio fix or seamless sign-in.

Timing is a text rehearsal. Check actual recorded audio, captions and end card together under 180 seconds. Verify public repository and video access signed out, current deadline and form before authorized submission.

At roughly 290 words, 125 words per minute uses about 140 seconds. Reserve the remaining 25 seconds across transitions and reading pauses. This estimate is not a recorded runtime.
