# WarningLoop · submission copy

When a household confirms a cold-wave warning, who checks whether they still need blankets? WarningLoop gives coordinators two independent answers. Households can queue a request offline. Coordinators see unresolved needs, the reasons behind each priority and what limited volunteers can cover before deadlines. An independent check replays travel, service, return and capacity constraints before a human approves work. Road closures and volunteer withdrawal trigger fresh review.

We tested synthetic Delhi visits on directed OpenStreetMap roads and a separate public practice grid. In one consented Telegram drill, a participant reported receipt and we verified distinct assistance and receipt callbacks. AWS SAM CLI ran the backend locally with DynamoDB Local, recovered a stalled worker and restored the revised schedule in a second Lambda container. Identity and queue delivery were simulated. The interactive browser uses SQLite separately. No managed AWS deployment or emergency dispatch. OpenAI Codex assisted with code, testing and documentation.

## What actually ran

~~~mermaid
flowchart TB
  S[NDMA SACHET RSS and CAP] --> P[Separate preview and provenance]
  H[Household inbox] --> Q[IndexedDB pending actions]
  Q --> A[Local FastAPI and SQLite]
  A --> C[Coordinator review]
  C --> R[Candidate tours and CP-SAT]
  R --> V[Independent schedule replay]
  V --> D{Human approval}
  D -->|Approved| W[Scoped volunteer stops]
  W -->|Withdrawal| C
  C -->|Closure invalidates approval| R
  T[Consented Telegram drill] --> B[Private polling and callback records]
  subgraph Local AWS trial
    I[Fixture identity and queue events] --> L[SAM Lambda container]
    L -->|Lease recovery and validated writes| M[(DynamoDB Local)]
    M --> N[Second container restores revision 8]
  end
~~~

## Recording · 2 min 45 s

Record short clips, then narrate the quoted lines. Use a clean browser profile and [local setup](GUIDE.md). Capture only app content, with no addresses, terminal prompts, private geometry, flood layer or device identifiers. Crop Delhi clips to text panels and use the public practice grid for a map cutaway labelled **Lucknow · synthetic grid**. Keep the geometry private even in thumbnails. Show [run 49](../evidence/final49.md) for evidence cards. No provider resend.

|Time|Picture and action|Narration|
|---|---|---|
|0–12|Open on H-001 with Receipt confirmed and Open requests · Blankets.|“I got the warning. I still need blankets. If our dashboard only counts receipts, this family disappears. WarningLoop keeps them on the list.”|
|12–25|Show Source48 ID, sent time and state, then Coordinator → Delhi road drill. Label the cut Synthetic Delhi.|“This is a real sample from India’s SACHET feed. Its reference was unresolved, so we did not activate it. Everything that follows is a separate cold-wave exercise.”|
|25–48|Household tab after Delhi reset. Wait for service worker control. DevTools Network Offline, Request help with Blankets, reload, No throttling, Confirm receipt. Cut to Telegram21 evidence.|“The request survives a reload without connectivity. When the network returns, it syncs. Confirming receipt leaves the blanket request open. In a separate consented Telegram test we verified both kinds of reply. Neither proves safety.”|
|48–72|Coordinator H-001 priority reasons, Build proposal, unassigned counts and route review. Check availability and safety, Approve exercise. Volunteer 01 first visit.|“One volunteer cannot visit every home. We show why each household ranks where it does and who is left out. The solver selects deadline-aware tours. Separate code replays each schedule before I review and approve it. Only then does the volunteer see the visit.”|
|72–99|Set Starts in minutes to 0, keep 10 minutes and Ice, Schedule closure, confirm affected legs. Build proposal. Enable volunteer 02, review and approve. Volunteer 01 Mark unavailable. Review and approve again. Show Volunteer 02 H-001.|“Ice blocks a segment used by two visits. Approval is withdrawn. The new route avoids that segment. Now a second volunteer joins and the first becomes unavailable. After another safety review, volunteer two takes the blanket visit. The request stays open until fulfillment is recorded.”|
|99–115|Browser49 retry line and [Telegram21](../evidence/telegram21.md) duplicate counts.|“What if the server saved the request but the reply never arrived? We dropped a successful response. The browser reused the same operation key and cleared the queue. A stale change stays visible for review.”|
|115–140|Pre-record the SAM command from [setup](../evidence/sam43.md). Crop output to LOCAL DRILL and RESTORED. Show diagram.|“This browser runs on SQLite. Separately, AWS SAM ran our backend locally with 500 synthetic households. We forced a worker lease to expire and replayed queue events. A second Lambda container recovered revision eight from DynamoDB Local. Identity and queue delivery were simulated.”|
|140–157|Show [mumbai03](TRIALS.md) Delhi 500 rows and historical graph caption.|“Across three seeds on our earlier Delhi graph, the solver averaged 36 high-priority misses versus 98 for nearest-first. Priority-first also achieved 36. These are simulated workloads, and weighted gains can still leave more high-priority households behind.”|
|157–165|Return to the two H-001 states. Credit OpenAI Codex and © OpenStreetMap contributors, ODbL.|“A warning received is only the first step. The question is who still needs a visit.”|

Before submission check captions, duration under 180 seconds, credit legibility, signed-out repository and YouTube access, current form and deadline. Obtain explicit publication and submission permission. Keep the original private history intact.
