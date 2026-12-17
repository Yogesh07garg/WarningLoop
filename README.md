# WarningLoop

WarningLoop is a winter outreach drill for households, volunteers and coordinators. A household can confirm receipt and still need blankets. The coordinator sees both facts, reviews a road-based proposal and decides whether to approve it. A blocked road withdraws the affected proposal for review.

**Synthetic exercise only.** No emergency dispatch, verified shelter inventory or claim of physical safety. Start with the [local setup and storyboard](docs/GUIDE.md). The rehearsal server binds to loopback and uses rehearsal.db. Keep warning.db private. Never use real household data.

|Question|Where to look|
|---|---|
|What actually passed?|[Acceptance matrix](docs/CLOSURE.md), [Telegram evidence](evidence/telegram21.md)|
|How do assignments and failures work?|[Architecture](docs/CLOUD.md), [solver experiments](docs/TRIALS.md), [recovery](docs/RECOVERY.md)|
|What ran on a laptop?|[Delhi and constrained runs](evidence/jobs23.md), [provider fixtures](evidence/channel25.md)|
|What is still gated?|[Mumbai cost review](docs/MUMBAI.md), [participant checklist](docs/PARTICIPANT.md)|
|How can I explain the design?|[Interview practice](docs/INTERVIEW.md), [recording draft](docs/SUBMISSION.md)|

[Run the SAM and DynamoDB Local workflow](evidence/sam43.md) or review the [release checks](evidence/release44.md). The browser uses SQLite separately. AWS deployment and submission remain unverified. OpenAI Codex assisted with implementation, testing and documentation. Road data © OpenStreetMap contributors under the [ODbL](https://www.openstreetmap.org/copyright). Private extracts, flood assets and participant evidence are excluded from distribution.

[Latest local evidence](evidence/gate32.md) · [AWS hold and cost sensitivities](docs/APPROVAL.md) · [Third-party inventory](docs/ATTRIBUTION.md)

## Original planning notes · historical
**From warning sent to warning received.**
Planning only, prepared December 9, 2026. Extract this directory into a fresh workspace; do not copy generic lab code. Before official opening, read and review only. Confirm current organizer rules and student verification separately. At opening, initialize the product repository and give Codex START_CODEX.md. Keep reference reports private if they contain restricted material; review before publication.

Read AGENTS.md first, then specs/PROJECT_SPEC.md, IMPLEMENTATION_PLAN.md and the remaining specifications. The original 29 feature IDs are stable; F13 SMS is optional, F30 chatbot is optional, in-app notifications are mandatory within F03/F23. All other features remain mandatory targets. No product feature is marked passed yet.

The included reports are the accessible first-stage files. The user reported a second stage (real roads through 1,000 destinations, reduced in-flight churn, nine urgent-task snapshots passed, Helsinki translation failed, Linux/native Lambda emulator and desktop offline/audio passed). Raw second-stage evidence was not supplied in these files. Replace or supplement reference reports with the actual updated reports when available; never infer exact measurements. The specifications are proposed engineering contracts, not executed code or organizer approval.
