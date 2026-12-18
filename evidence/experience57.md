# Experience57 · 18 December 2026

Local Windows and Edge. Rollback tag rollback-df99b69 at df99b69. UI c3e26e4, regression and launcher a44d840. OpenAI Codex assisted. No provider calls for delivery, paid AI, publication, managed deployment or recording. Original acceptance stays at 8 PASS, 19 PARTIAL, 0 FAIL across 27 mandatory contracts. F13 OPTIONAL_NOT_BUILT, F14 PARTIAL, F30 PARTIAL. [Original criteria](../docs/CLOSURE.md) and [physical checklist](../docs/MOTOROLA.md).

## What changed

- Welcome has three primary roles, a separate backup entry and an original winter SVG. Hosted sign-in is preserved. The operational navigation and mobile guide respect the role session.
- Coordinator filters update the queue and Delhi markers together. Open requests sort first, then descending score. Selecting a point highlights the corresponding row. For more than 200 results, each compact row expands on selection. Reasons and identifiers remain available. Fit map, attribution and route styles remain separate from the synthetic grid.
- Household choices replace the dropdown. Request help is an explicit second action. Confirming receipt does not close assistance. The warning transcript retains the English and draft Hindi text. The remaining controls and guide use English. Offline records, discard confirmation, withdrawal, approval and fulfillment checks remain in place.
- Volunteers see remaining stops, modeled arrival, contact controls, a route timeline, availability and a location shortcut. An itinerary change during the session is flagged. A fresh login only knows the current plan. Disconnected users cannot start or advance a visit. Contact reporting for an earlier encounter remains possible.
- F30 uses deterministic English pattern matching and suggested questions in Guide.tsx. Current role props plus curated workflow text supply responses. Unknown and unsupported topics get a fallback. Cached or pending state suppresses snapshot answers. No new endpoint, transcript persistence, model, action callback or inference dependency. The component is bundled with the app. Omit it with VITE_GUIDE=off or ?noGuide. No general alert-text Q&A, comprehensive intent coverage, multilingual guide or independent grounding review. Keyword matching can misunderstand compound questions.

## Verification

Run labels correspond to local files under .local. Browser runs use isolated synthetic databases. Screenshots under evidence/private remain local. Run python -m tests.screens product57r to reproduce the views. Use a new prefix to retain earlier runs.

- unit57r.log · python -m pytest -q tests, 78 passed in 30.76 s, one Starlette TestClient deprecation warning. Ruff backend and tests, Prettier src, TypeScript noEmit and mypy backend passed. Vite retained its existing lucide-react directive warning.
- browser57r.log · python -m tests.browser. Checked offline reload, sync ordering, session recovery, duplicate recovery after dropped 200, conflict retention and redaction, receipt independent of assistance, role isolation, speech callbacks, draft Hindi transcript, GPS denial and revocation with emulated fixes, disconnected volunteer release, Delhi routes, keyboard selection, private layer toggle, simulated preview outage and retry. Confirmed grouped and individual counts, filter parity, compact priority explanation and no horizontal overflow for 1,000 households. public57final.log · python -m tests.public_browser passed all roles on the offline grid. No repeat live feed sampling.
- screens57r.log · all roles at 360, 390, 1280, 1366 and 1440 CSS pixels. Checked names, widths and map controls. The disabled guide left household selection working. At 360 and 1440 tested suggested answers, unknown and cross-role fallback, navigation and absence of write requests during the guide interaction. Checked offline status and static guidance. Coordinator list-to-map selection and unconfirmed filter parity passed. Route review after restriction showed 8 stops and a changed Household 001 distance from 1,042 to 1,198 m. Volunteer 02 received the stop after withdrawal and new approval. Test dialogs auto-accepted. Manual safety review remains necessary.
- restore57.log · scripts/local-trial.ps1 on an internal Docker network. Request 6b282169-f6b7-4802-8a7c-3922b9dcdffb, 500 households, expired lease, 16 primary stops independently validated at revisions 5 and 8. A second Lambda invocation b5c994db-ae3c-4622-8031-fcf353bfc2a7 restored DynamoDB Local revision 8. Synthetic auth and direct invocation leave hosted AWS and real queue behavior unverified.

## Measurements

Production builds before edits and after, Vite decimal kB. Standard JS 421.67 → 431.92, CSS 29.14 → 37.08. Compressed JS 131.47 → 135.11 and CSS 10.48 → 12.57. Combined gzip increase 5.73 kB. See base57.log and the second build in sam57final.log.

Matched focused Edge replay in paired57before.log and paired57after.log, milliseconds rounded. Baseline from the df99b69 archive with cached npm packages and the same backend. Archive Tailwind output was larger than the original in-place build, so size comparison uses only the in-place builds. The focused replay combines the first Delhi journey in tests.screens with keyboard selection and the large reset in tests.browser. Each side is a single observation, including browser automation and local scheduling.

|Observation|Before|After|
|---|---:|---:|
|1440 coordinator navigation through role entry|464|502|
|360 household navigation through role entry|231|380|
|Offline reconnect to recorded Blankets|206|203|
|Plan click through automated approval display|1191|1174|
|Keyboard picker focus through tooltip|50|59|
|Large reset through grouped count|543|519|
|Same reset through 1,000 individual markers|633|600|
|Outstanding filter through marker removal|69|57|

The complete journeys varied. Before edits, base57.log measured 397 and 488 ms for the two large milestones, timing57.log measured 393 and 462 ms. The first redesign in browser57b.log took 618 and 1,321 ms with 523 ms filtering. A content-visibility experiment worsened individual display to 2,919 ms. Removed it and switched large lists to compact links. browser57final.log measured 607 and 682 ms with 57 ms filtering. browser57r.log during other local work took 2,635 and 2,729 ms with 59 ms filtering. The delay occurred before grouped display. Receipt propagation was 1.463 s in base57 and 1.565 s in browser57r. Mobile household entry in screens57r was 225 ms initially and 243 ms on the approved drill. Timing variance and the intermittent long reset remain release risks. No device performance claim.

## Failures and retests

Initial JSX build failed on a mismatched map expression. Corrected and rebuilt. A hidden guide question matched the old Next text selector. Changed it to the visible next-household heading. The initial priority assertion matched both question and score. Scoped it to the selected row’s strong score. browser57r and screens57r passed. Early screenshots revealed squeezed mobile input, mid-word wraps, hover contrast loss, an offscreen pending notice and a loading capture taken after the response. Corrected styles, removed the redundant select and held the inbox response for loading evidence. Rechecked final images.

## Private screenshots

Open evidence/private/Experience57.html for a local inspection gallery. All filenames below start with product57r- and end in .png in that directory.

|Screen|Suffix|
|---|---|
|Welcome, coordinator, map with priority queue|welcome, overview, coordinator-1440|
|Warning and receipt with open blankets|warning, household-1440|
|Next approved visit, replacement after withdrawal|top-volunteer-1440, handoff|
|Guided assistant|guide-coordinator-1440|
|Mobile coordinator, household, volunteer and guide|top-coordinator-360, top-household-360, household-360, top-volunteer-360, guide-volunteer-360|
|Loading, offline, denied backup access|loading, offline, error|

## Additional checks

entry57.log compared four alternating fresh Edge contexts per build on the grid. Median navigation through the interactive fieldset was 247 → 242 ms for the 1440 coordinator and 227 → 275 ms for the 360 household. One redesigned household run took 970 ms. These small samples show variation and cannot establish a guaranteed latency. At 360 CSS pixels, the new build with 200% root font and reduced motion reported 360 document width, zero guide horizontal overflow and zero running animations on all three screens. Escape returned focus to Guided assistant. This is a desktop simulation. Some labels use fixed pixel sizes. Physical text scaling, TalkBack, audible playback and fluent Hindi review remain open.

SAM baseline sambase57.log used run sam-8093-20261218-104359-43840. The first redesigned rehearsal sam57final.log used sam-8093-20261218-174458-9564. Both finished handoff. First redesigned offline recovery was 7.98 s. While the separate restore test rebuilt the shared rapid image, cleanup by image ancestry missed the running browser Lambda. Verified the exact container against the launcher log, stopped it and removed the disposable network. Updated scripts/sam-web.ps1 to check the original container image name only within the current run's network. Retested separately from the restore job.

sam57r.log · sam-8093-20261218-174942-11564 completed all three roles at both widths, offline recovery, closure, changed geometry, reapproval, handoff and automatic cleanup (exit 0). Approved-drill entries at 1440 in seconds, baseline → retest, were coordinator 4.074 → 4.124, household 4.546 → 4.035 and volunteer 4.514 → 4.045. At 360 they were 3.508 → 3.551, 5.551 → 4.064 and 4.532 → 6.089. Backup role entry after withdrawal was 8.614 → 10.187. SAM reconnect took 6.949 s on retest. The original SAM run verified recovery without a separate sync timestamp.

After the restriction the interval from Plan click to visible approval control and reading route text was 0.042 s at baseline and 2.865 then 2.860 s on SAM. SQLite screens57r measured 0.035 s. This selector can see an existing replacement from closure processing. It does not establish job completion time. The increased SAM delay remains unresolved. Do not certify performance parity. Before release, measure closure through the new validated revision on an idle host, including worker and polling timestamps, and repeat on the phone.

noGuide57.log ran the entire tests.browser journey with ?noGuide on the entry URL. All workflows through the final flood transcript completed. Individual markers took 654 ms and filtering took 50 ms. scan57r.log reviewed 650 blobs, 412 trees and 81 commits with scripts/public_scan.py. Historical paths and Git author mail remain a publication concern. No credential, provider token or private key pattern match. This is a limited scan. The environment had no pip module and the sandbox denied the uv cache, then uv pip check --offline --no-cache found 58 compatible installed packages.
