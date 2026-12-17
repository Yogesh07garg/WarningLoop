# SAM43 · local submission path · 18 December 2026

From 1910faa, Windows Docker Desktop Linux engine, SAM CLI 1.175.0, local Lambda Python 3.12 image, DynamoDB Local 6ada631ec7aa. First invocation failed because an empty AWS profile was interpreted as a named profile. Removed the variable in the child process. Retest request c0c0f460-4cb3-488a-9fad-c76e51d838e9 completed in 3138.72 ms. Local REPORT billing fields are emulation.

Run from repo root in PowerShell with Docker running. The first three commands prepare dependencies on a new machine. Use Python 3.12.

~~~powershell
python -m venv .local/sam42
.local/sam42/Scripts/python -m pip install aws-sam-cli==1.175.0
docker build -f infra/Dockerfile -t warningloop:verified-base .
docker pull amazon/dynamodb-local:latest
pwsh -NoProfile -File scripts/local-trial.ps1
~~~

Recorded run reused cached verified-base 1322d916c412 and DynamoDB Local. Check image IDs before comparing. The script copies current backend modules and a test-only adapter into a disposable test image. Never push this image. The named internal Docker network has no published database port. SAM may also attach its default bridge. Explicit local credentials, disabled metadata and fixed database endpoint. No actual provider, IAM, Cognito, SQS or managed AWS calls required.

Local alternative PASS for this automated workflow only. Cold wave seed 17, 500 households, reset → receipt alone → independent Blankets request → queued job → simulated occupied worker then forced expired lease → duplicate queue envelopes → validated revision 5 (16 primary stops, 0.265 s) → fixture coordinator approval → closure withdrew approval → validated revision 8 (16 primary stops, 0.166 s). Every POST replayed. Re-read DynamoDB state between steps, including outstanding help at the end. Data persisted across operations inside one invocation. No restart durability claim. Database and network removed. Role verification patched only in test, review simulated. No live warning or actual dispatch. The browser drill runs separately on SQLite. Show both paths explicitly during recording.

[Organizer event](https://www.wemakedevs.org/aws/winter) lists local AWS tools and equal judging consideration. [Rules](https://www.wemakedevs.org/aws/winter/rules) require public source, short writeup and YouTube demo under three minutes. Keep the 165-second storyboard, use 20 seconds of its architecture segment for SAM command and output. F21 and F24–26 hosted requirements remain PARTIAL.

## SAM44 · separate container retest

Singleton stream arrays with matching Keys, two deliveries per job. Request 5e6eb509-1c60-4ee9-b0c4-5af106289382 took 3387.11 ms, validated revisions 5 and 8 with 16 primary stops each (0.341 and 0.320 s). Separate SAM container request ab832ba2-1ed2-4000-8400-d6f85bc54eca restored revision 8 in 1070.52 ms, independently checked the unapproved closed-road schedule, receipt and open Blankets request. The database survived Lambda replacement only. Database and network removed after verification. Timings exclude SAM image preparation. Use a recorded excerpt showing both invocations rather than waiting for Docker during narration.
