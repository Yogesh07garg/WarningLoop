# Delhi winter drill rehearsal

Use synthetic data only. No recording or release until participant approval. Keep the drill banner, road attribution and limitations visible. Use the [README](../README.md) for prerequisites. The SQLite build on port 8091 and SAM Local on 8092 have separate state. Use a fresh browser profile for each session. Do not reuse a profile containing unsynced changes.

For a repeatable set of frames, build the standard frontend, create evidence/private if missing and run `.venv/Scripts/python -m tests.screens preview58` once from the root with Edge installed. Use a different prefix for subsequent runs. This uses a temporary SQLite database and accepts test dialogs automatically. For a live rehearsal use separate role tabs on the same server. No location permission is needed.

|Frame|Action and visible checkpoint|
|---|---|
|Welcome|1440 × 900. Start at the three role choices. Open Coordinator at 1440 × 820 and choose Delhi road drill. Wait for Central Delhi.|
|Offline request|Open Household at 360 × 820. Wait for the service worker to take control. Take only that tab offline. Choose Blankets and Request help, reload and show the pending request.|
|Receipt|Reconnect. Wait for Open requests · Blankets before confirming receipt. Show both Receipt confirmed and the open request. Leave fulfillment untouched.|
|Priority|Coordinator sees Household 001 received with outstanding Blankets. Show on map and expand Why this priority. Ask the guide who needs help first. Return to all households.|
|Approval|Plan volunteer visits. Review the proposed route, availability, restrictions and safety before confirming approval. Verify eight stops. Volunteer 01 sees Household 001 first.|
|Restriction|Keep the default first segment 7100760227 / 9873623192 and Ice for ten minutes. Set Starts in minutes to 0. Schedule closure and inspect affected stops before confirming. Wait for approval to clear and the revised plan to appear automatically. Household 001 changes from 1,042 to 1,198 m. Do not submit another plan.|
|Handoff|Enable volunteer 02. Wait for V2 legs, review and approve again. From Volunteer 01 choose Mark unavailable. Wait for the coordinator to see that status. Review the replacement and approve. Open Volunteer 02 at 360 × 820. Show Household 001 and Blankets. Do not mark assistance delivered.|

If the observed route or approval differs, pause and inspect the current state. Travel times are estimates. No live navigation, independent safety certification, provider delivery or emergency response is demonstrated. SAM Local uses direct invocation and test identities. Keep any footage of it labeled separately.
