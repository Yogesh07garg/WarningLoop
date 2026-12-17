# Private submission draft

## Short writeup

A household can read a cold-wave warning and still need blankets. WarningLoop keeps those facts separate. In a synthetic Delhi exercise, households request help, a coordinator reviews unresolved needs and volunteers receive only approved work. Directed road paths, deadlines and frozen visits constrain the proposal. A separate validator checks each proposed schedule.

The local implementation uses React, TypeScript, Python and SQLite. A participant received a private Telegram drill and returned independent receipt and assistance callbacks. Android testing is pending. Optional WhatsApp has fixture coverage only and remains disabled by default. The public alert preview samples SACHET separately from the synthetic exercise.

The Mumbai design uses Cognito, API Gateway, Lambda, DynamoDB, EventBridge Pipes and SQS. We tested conditional publication and recovery with DynamoDB Local and a constrained Linux container. Actual AWS execution remains unverified. Replace this paragraph with measured deployment evidence only after approval and a successful run.

OpenAI Codex assisted with code, tests and documentation. Road geometry © OpenStreetMap contributors, ODbL. Review third-party licenses and exclude private flood data, contact details, credentials and personal locations before release.

## Recording script · 165 seconds including transitions

|Seconds|Picture and narration|
|---|---|
|0–10|Title over a synthetic cold-wave drill. Who still needs heat after reading a warning?|
|10–20|Show a genuine dated SACHET sample with source and freshness. Cut explicitly to the synthetic exercise.|
|20–45|Use redacted telegram21 evidence with permission. Show the separate welfare and blanket requests, then an in-app acknowledgement. Receipt cannot establish safety. Omit optional WhatsApp.|
|45–65|Filter outstanding work. Follow one household through the score, cutoff and unresolved assistance list.|
|65–90|Zoom to Delhi streets and credit OSM. Explain an unassigned stop and show independent validation before coordinator approval.|
|90–115|Begin a visit, close an edge on its path and show withdrawal, the revised proposal or pause, and renewed review.|
|115–130|Queue help offline, reopen and reconnect once. Show the Hindi draft, transcript and keyboard focus.|
|130–155|Reserve for actual Mumbai execution. Match redacted request and job IDs to a controlled failed delivery, retry and one stored effect. Label elapsed time across cuts.|
|155–165|Show 29.183 s initial and 31.481 s penalized replan in one constrained Linux trial, zero validation violations. Churn varied. Credit OpenAI Codex. No dispatch.|

## How one request reaches a volunteer

~~~mermaid
flowchart LR
  H[Household device] -->|stable operation ID| Q[(IndexedDB)]
  Q -->|scoped retry| A[JWT API]
  C[Coordinator] -->|review and approve| A
  S[SACHET sample] -->|preview only| A
  A -->|conditional transaction| D[(DynamoDB)]
  D -->|job stream via Pipe| P[SQS planner]
  P --> W[Worker]
  W --> V[Independent validator]
  V -->|job token and drill revision match| D
  D -->|operation stream via Pipe| B[SQS audit]
  B --> R[Redacted audit worker]
  A -->|approved scoped stops| F[Volunteer]
~~~

This is the proposed hosted path. A lost response can replay the same operation ID. A changed request using that ID is rejected. A background worker proposes routes while the browser stays available. The validator independently checks feasible travel, timing, capacity and frozen work. A new road closure changes the drill revision so a late worker cannot publish over it. Approval remains a separate human decision.

Select Delhi before entering any responses. Use the household and coordinator in separate tabs and a scoped volunteer in a third. Rehearse the closure against an actual proposed edge. Keep snapshots private. If AWS evidence is missing, stop before recording a submission. Check the final duration, signed-out access and actual submission form before requesting release permission.
