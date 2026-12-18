# WarningLoop

[Release 59 verification](evidence/release59.md) · [Reproduce the Delhi demonstration](docs/DEMO58.md)

**“I got the warning. I still need blankets.”** WarningLoop helps a coordinator decide who needs a visit before a cold night. A household can confirm receipt without closing its request. A volunteer sees approved work only. No real dispatch, safety assurance or live hazard coverage.

## Run the integrated winter drill

**Start here** · [Browser → SAM Local → DynamoDB Local](evidence/integration53.md). After setup run `pwsh -NoProfile -File scripts/sam-web.ps1` and open http://127.0.0.1:8092. Choose Delhi road drill and use separate tabs for each role. Synthetic identities and direct worker invocation. Keep the attribution visible.

### First launch on Windows

Use Python 3.12, Node 24, PowerShell 7 and Docker Desktop with Linux containers. Run from the repository root with internet access for dependencies. Leave hosted settings and WARNINGLOOP_OSM unset. No AWS account is needed for this local path.

~~~powershell
py -3.12 -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
npm.cmd --prefix frontend ci
py -3.12 -m venv .local/sam42
.local/sam42/Scripts/python -m pip install aws-sam-cli==1.175.0
docker build -f infra/Dockerfile -t warningloop:verified-base .
docker pull amazon/dynamodb-local:latest
pwsh -NoProfile -File scripts/sam-web.ps1
~~~

Wait for Uvicorn before opening the browser. If the default ports are occupied, append `-Alternate` and use http://127.0.0.1:8093. Start each disposable database session in a fresh browser profile. Finish or reconcile pending work before stopping the launcher. The launcher removes its local database on exit. For an automated Edge check add `-Rehearse` instead of interacting with the drill. See [release checks and limitations](evidence/release56.md).

## Using the drill

Choose one role per tab. In Coordinator, open the request filter or choose Show on map to inspect a stop. Above 200 results, choose View details first. Review route changes, availability, deadlines and safety before approving. Volunteer 02 is available only when enabled. In Household, select an assistance option and press Request help. Confirm receipt separately. Reconnect in the same role to reconcile pending changes.

Guided assistant matches English questions locally to workflow help and the current role’s screen. It cannot act for you. Check the screen again before acting. Append `?noGuide` to the entry URL to omit the guide, or build with `VITE_GUIDE=off`. [Experience57 verification and limits](evidence/experience57.md)

## Fallbacks

1. **AWS execution** · Follow [SAM setup](evidence/sam43.md) with Python 3.12, Docker Desktop Linux containers and PowerShell 7. Run `pwsh -NoProfile -File scripts/local-trial.ps1`. Look for LOCAL DRILL, validated revisions 5 and 8, then RESTORED in a second Lambda container. DynamoDB Local retains the state between invocations and is removed on exit. Identity and queue events use test fixtures. No managed deployment.
2. **Interactive drill** · Follow [Windows setup](docs/GUIDE.md). Open http://127.0.0.1:8091/ in three tabs. Choose Coordinator, Household and Volunteer. Request Blankets, confirm receipt, review Household 001 and choose Plan volunteer visits. Check safety and capacity before approval. Close link 0–1 and review again. This browser uses SQLite independently of SAM. Keep the server on loopback and use synthetic records only.

The public build starts on the Lucknow practice grid. A [smaller Delhi road database](data/README.md) is included. The historical full extract and flood raster are excluded. [Asset boundaries and acquisition](evidence/release44.md) explain why the historic graph cannot be reproduced exactly. Road data © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright). Install dependencies upstream. Preserve the generated THIRD-PARTY.txt with the web build. [Notices](docs/ATTRIBUTION.md)

## Evidence for judges

- [Run 49 and source provenance](evidence/final49.md) · [Architecture and 165-second demo](docs/SUBMISSION.md)
- [One consented Telegram drill](evidence/telegram21.md) · [Independent validation and tradeoffs](docs/TRIALS.md)
- [Original acceptance matrix](docs/CLOSURE.md) · [Device test](docs/MOTOROLA.md) · [Interview notes](docs/INTERVIEW.md)

[Release checklist and independent reviews](docs/READY54.md) · [Motorola observations](evidence/motorola55.md) · [Recording rehearsal](evidence/release55.md) · [Privacy review](docs/PRIVACY55.md)

ChatGPT supervised development. OpenAI Codex assisted with implementation, testing and documentation.

## Licensing

The [MIT licence](LICENSE) covers original WarningLoop source and its accompanying original documentation. The [Delhi road database](data/README.md) is © OpenStreetMap contributors under ODbL 1.0. [Third-party packages](docs/ATTRIBUTION.md) retain their own terms. Restricted flood inputs and derivatives, private evidence and recordings are excluded from distribution.

## History and privacy

For publication, the participant replaced personal email addresses in Git metadata with a GitHub no-reply address and replaced Windows home-directory prefixes in historical test logs with %USERPROFILE%. These changes produced new commit IDs. All 89 original commits retain their author and committer names, dates, messages and parent relationships. Older hash references identify the private originals. The original repository and commit mapping remain private. The release files are unchanged apart from this disclosure, added in a separate commit. Earlier notes about permission to publish personal details are superseded.
