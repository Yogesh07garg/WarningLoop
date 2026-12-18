# Release 59 · Final local rehearsal · 18 December 2026

Local fallback tag rollback-f04229b preserves [Release 58](release58.md). Interface and regression checks abf6d0e. Asset guards cb76bec. OpenAI Codex assisted with implementation, tests and documentation. No changes to the API, role scope, dependencies, polling or assignment logic.

## Recording handoff

Use the [Delhi rehearsal](../docs/DEMO58.md) with SQLite for the main demonstration. Keep the drill banner visible and include the full map attribution when showing the route. Use a separately labelled SAM Local segment. Only synthetic records and auto-accepted test dialogs were used. No real safety review, provider send or managed AWS run. No video or publication.

The first screen shows the cutoff, warning, six metrics, map and highest-ranked open request at the tested desktop sizes. At 360 × 820 the household transcript and assistance choices precede the separate receipt control. Show on map reveals independent response fields on the selected coordinator record. Only an approved current route supports assignment. The household payload omits assignments, so that field reads “Not shown here”. Open requests and previously reported fulfillment can coexist. Contact does not fulfill a request. A receipt never establishes safety.

Private evidence in evidence/private/Release59.html and Release59-Screenshots.zip contains 41 standard frames including two reduced-motion welcome frames and a Lucknow request view, plus 12 SAM Local frames. ZIP integrity checked. No private overlay included. Keep all private captures outside the public repository.

## Observed results

Run names refer to private logs under .local. Tests ran on this Windows host with Edge. The initial sandbox launch failed in draft59.log. The external local run draft59edge.log passed. Mobile wrapping in the first Close button and coordinator shortcuts was corrected before the recorded runs.

- screens59.log passed at 360, 390, 1280, 1366 and 1440 by 820. Desktop map top was 529 CSS pixels. The first request badge started at 564, 564 and 542 pixels respectively. Verified unconfirmed with Blankets, confirmed and approved with no fulfillment, then explicit reported fulfillment. Offline synchronization took 0.212 s and scheduled closure through a changed route awaiting review took 0.428 s.
- sam59.log, sam-8093-20261218-182534-37564, passed at 360 and 1440 through the unified SAM Local and DynamoDB Local application. Sync took 5.937 s, closure through review 4.047 s and Volunteer 02 entry 5.061 s. Both rehearsals kept eight stops, changed the first leg from 1,042 to 1,198 m, cleared approval and transferred Blankets after withdrawal and reapproval. The disposable SAM session exited successfully. Explicit fulfillment was exercised on SQLite only.
- Guide tests covered suggestions, typed questions, navigation, focus, fallback, offline limits, no writes and ?noGuide. The assistant still uses local English matching. scale59.log exercised Enter, Escape, restored focus and reduced motion at 360 × 540 with 100%, 150% and 200% root font sizes on the three roles. motion59.log checked the welcome at 360 and 1440. No physical keyboard, phone, screen reader or full accessibility certification.
- browser59a.log and browser59b.log passed receipt and contact independence, queued requests, reload, stale conflicts, lost response replay, role isolation, keyboard selection, simulated GPS and speech, and map/filter parity.

|Run|First fetch to second response end|Grouped reset|1,000 markers|Filter|
|---|---:|---:|---:|---:|
|browser59a|178 ms|552 ms|656 ms|71 ms|
|browser59b|152 ms|385 ms|483 ms|56 ms|

Release 58 measured 625 and 542 ms for 1,000 markers. The two runs show variability with no consistent slowdown. No tail latency guarantee. Standard compressed JS and CSS grew by 0.79 and 1.06 kB respectively. No new required requests or marker animations.

## Release boundary

unit59.log recorded 78 passes and the existing Starlette deprecation warning. Ruff, mypy, polling, Prettier, TypeScript, production builds, Delhi digest and uv pip check passed. The latter needed a retry outside the sandbox because the cache was inaccessible. The existing lucide directive warning remains. public59.log and clean59.log passed the offline smoke test. A cb76bec Git archive used offline npm ci and the existing Python environment. Compiled CSS and JS hashes matched. npm59.log and pip59.log reported no known vulnerabilities for audited packages. No exhaustive security claim.

The web build rejects unexpected output files. Local negative checks rejected river.geojson, assets/overlay.tif and assets/tiles. The history scan now flags TIFF signatures, serialized polygon geometries and additional geospatial extensions. Only the reviewed Delhi XML and README belong under data. Never package the workspace, private raster, derived polygons, local refs or screenshots. Use reviewed tracked files and preserve [data terms](../data/README.md) and [attribution](../docs/ATTRIBUTION.md). These checks cannot detect every disguised asset.

Publication stays blocked. scan59early.log found historical personal email, 17 historical evidence paths and the previous screenshot ZIP in a private Codex capture tree outside main. Preserve original history. Obtain explicit privacy and publication decisions before any disclosure. No source licence applied. Participant options for original source include [MIT](https://choosealicense.com/licenses/mit/) for simple notice preservation or [Apache 2.0](https://choosealicense.com/licenses/apache-2.0/) for express patent terms and additional notices. Deferral keeps the release private. Confirm contributor rights and event terms separately.

[Original acceptance](../docs/CLOSURE.md) and outstanding independent language, safety and physical-device reviews remain unchanged.
