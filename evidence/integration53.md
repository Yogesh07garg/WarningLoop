# Integration53 · 18 December 2026 · Windows, Edge, Python 3.12

Tested implementation 7682d58 and [roads](roads52.md). Desktop browser, synthetic cold-wave exercise. No real dispatch, provider send or managed AWS. No changes to Terraform.

## Run it

Install local dependencies using [GUIDE](../docs/GUIDE.md) through the build step. Follow [SAM43](sam43.md) through the image pull. With Docker Desktop running, use PowerShell 7 at project root.

~~~powershell
pwsh -NoProfile -File scripts/sam-web.ps1
~~~

Wait for Uvicorn. Open http://127.0.0.1:8092 in three fresh tabs in a clean profile. Use a new profile for each server lifetime to avoid mixing offline records from different disposable tables. Select Coordinator then Delhi road drill. In Household request Blankets and confirm receipt. Review the proposal and safety before approving. In Volunteer inspect H-001. Follow [script](../docs/SUBMISSION.md) for reassignment. For the automated version run the following instead on a fresh instance. It resets synthetic state and accepts exercise confirmations automatically.

~~~powershell
.venv/Scripts/python -m tests.screens review --sam
~~~

Keep both ports on loopback. Ctrl+C ends the session and removes DynamoDB Local. Static UI and role chooser use tests/sam_web.py. State requests use serialized HTTP invocations of SAM start-lambda on 127.0.0.1:3052. tests/local_lambda.py calls cloud.dispatch and runs the worker directly for queued plans using the shared validator. Local test roles bypass Cognito. Queue transport and identity are emulated. No API Gateway, SQS or hosted latency claim. The only database client targets http://wl-db:8000 with explicit dummy credentials. The launcher disables metadata, profiles and telemetry. Never deploy the adapter. Service worker and IndexedDB stay in the browser. SQLite remains available separately on 8091 for device fault injection and source preview.

## SAM53

Fresh build, 100 synthetic households. Request IDs below are local SAM logs. Cold-wave Delhi reset e9a9bc92-893e-46c7-9163-96dfeb37738a. Offline request survived reload and committed after reconnection 9dbb4203-389f-4800-be11-418db3d8922a. Receipt a63511ac-0821-460f-96d5-e32a78216615 left Blankets open. Plan ed403738-1f90-44cc-a222-518fba89acaa, approval 751adfd5-b939-483e-b6dd-521f0b433853. Eight visits, 36 unassigned, zero open assistance requests unassigned. Ice 5a786797-7bb3-4e23-8d62-9270b0068434 cleared approval. H-001 and H-028 affected, first leg 1042 → 1198 m after rebuild. V2 enabled, reviewed, V1 withdrew a7add2ea-ec2d-40cb-b82e-a18e0b35490c. Fresh approval 8d5e149b-cab7-448c-825a-d07815a3f37e revision 15. H-001 visible to V2. Six private images evidence/private/final53-{coordinator,household,volunteer}-{360,1440}.png. No page errors or measured horizontal overflow. No actual human field review.

SAM52 earlier same journey finished revision 15, approval bd71b551-826b-4442-8d58-95c662bb27d2. While the database was running, a second SAM local invoke Trial with tests/web.yaml on wl52 read /api/v1/inbox as fixture household, request 2cce12f0-082b-4ac9-8e02-6b89801c600f, 1295.35 ms, 200 revision 15, ack true and Blankets open. This verifies cross-container persistence within one database lifetime. See SAM47 for expired worker and duplicate event tests.

## Regression and provenance

Unscoped pytest52 collected ignored feasibility dependencies and ended with five collection errors. Scoped pytest tests passed 76 in run52 and 77 in run53 after adding the distance check, one Starlette warning. Ruff import findings corrected. Ruff, backend mypy, Node poll, Prettier, TypeScript/Vite, actionlint 1.7.9 and npm audit (zero known vulnerabilities) passed. Build retains Lucide directive warnings. Browser53 on SQLite measured 1.563 s click to receipt, same-key recovery after dropped 200, stale conflict, keyboard selection and 1000 marker parity (grouped reset 0.418 s, individual 0.479 s). Public53 verified injected road placement failure. Export53 used git archive 7682d58, offline npm ci, build, 13 checkpoint tests and tests.screens export53 including detour and handoff without private inputs. Same laptop and Python environment. Independent signed-out installation unverified.

Source52 used python -m tests.public_browser --source in the private workspace. Browser received SACHET RSS and CAP 200/200 at Unix 1797561304.6036634, link 2 of 100. SHA-256 59732a99069b45c9687aec29f9aa1ff6893874cbdc18e839ec6f109e5225698f matches Source48. No activation. Source44 verified conditional 304. Browser53 injected outage. [NDMA website policy](https://sachet.ndma.gov.in/WebsitePolicy) requires prior permission for reproduction and prominent credit. Keep actual text, raw data and captures private. Sustained freshness and quota evidence remain open.

[JRC catalogue](https://data.jrc.ec.europa.eu/dataset/jrc-floods-floodmapgl_rp50y-tif) identifies an ODbL continuous depth product in metres. That does not establish the legend of the historical reclassified tile. For a future alternative verify the actual download, version, return period, nodata and licence before deriving an attributed subset. Neither raster nor derived polygons included.
