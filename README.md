# WarningLoop

**“I got the warning. I still need blankets.”** WarningLoop helps a coordinator decide who needs a visit before a cold night. A household can confirm receipt without closing its request. A volunteer sees approved work only. No real dispatch, safety assurance or live hazard coverage.

## Run the integrated winter drill

**Start here** · [Browser → SAM Local → DynamoDB Local](evidence/integration53.md). After setup run `pwsh -NoProfile -File scripts/sam-web.ps1` and open http://127.0.0.1:8092. Choose Delhi road drill and use separate tabs for each role. Synthetic identities and direct worker invocation. Keep the attribution visible.

## Fallbacks

1. **AWS execution** · Follow [SAM setup](evidence/sam43.md) with Python 3.12, Docker Desktop Linux containers and PowerShell 7. Run `pwsh -NoProfile -File scripts/local-trial.ps1`. Look for LOCAL DRILL, validated revisions 5 and 8, then RESTORED in a second Lambda container. DynamoDB Local retains the state between invocations and is removed on exit. Identity and queue events use test fixtures. No managed deployment.
2. **Interactive drill** · Follow [Windows setup](docs/GUIDE.md). Open http://127.0.0.1:8091/ in three tabs. Choose Coordinator, Household and Volunteer. Request Blankets, confirm receipt, review H-001, build a proposal and approve it after checking capacity. Close link 0–1 and review again. This browser uses SQLite independently of SAM. Keep the server on loopback and use synthetic records only.

The public build starts on the Lucknow practice grid. A [smaller Delhi road database](data/README.md) is included. The historical full extract and flood raster are excluded. [Asset boundaries and acquisition](evidence/release44.md) explain why the historic graph cannot be reproduced exactly. Road data © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright). Install dependencies upstream. Preserve the generated THIRD-PARTY.txt with the web build. [Notices](docs/ATTRIBUTION.md)

## Evidence for judges

- [Run 49 and source provenance](evidence/final49.md) · [Architecture and 165-second demo](docs/SUBMISSION.md)
- [One consented Telegram drill](evidence/telegram21.md) · [Independent validation and tradeoffs](docs/TRIALS.md)
- [Original acceptance matrix](docs/CLOSURE.md) · [Device test](docs/MOTOROLA.md) · [Interview notes](docs/INTERVIEW.md)

[Release checklist and independent reviews](docs/READY54.md) · [Motorola observations](evidence/motorola55.md) · [Recording rehearsal](evidence/release55.md) · [Privacy review](docs/PRIVACY55.md)

ChatGPT supervised development. OpenAI Codex assisted with implementation, testing and documentation.
