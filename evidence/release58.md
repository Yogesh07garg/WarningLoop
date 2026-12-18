# Release 58 · 18 December 2026

Local demonstration freeze from 29da1c0. Rollback tag rollback-df99b69 preserved. Application changes b8433a5 and e2445d1. OpenAI Codex assisted with code, checks and documentation. Run logs below are private under .local. [Demo states](../docs/DEMO58.md).

## Performance decision

Use SQLite for the primary interaction and label SAM Local separately. Two sequential Edge runs on synthetic data, without parallel test suites during reset, used the same Windows machine and production assets.

|Run|First fetch to second response end|Click through grouped count|Click through 1,000 markers|Filter|
|---|---:|---:|---:|---:|
|browser58a.log|185 ms|557 ms|625 ms|55 ms|
|browser58b.log|178 ms|432 ms|542 ms|76 ms|

Resource Timing includes local transport, processing and transfer. The remaining 372 and 254 ms to grouped count include click scheduling, UI work and test waits. Changing to individual markers added 68 and 110 ms. The [earlier 2,729 ms observation](experience57.md) remains unexplained. Neither repeat suggests sustained rendering degradation. No tail latency or device guarantee.

The earlier 42 ms and 2.86 s SAM measurements started after scheduling a restriction and clicked Plan again. The review button could already exist. In sam58.log (sam-8093-20261218-175836-34900), that timer ended at 2.882 s before the redundant job POST completed. The schedule POST spent 3,026 ms queued and 1,521 ms invoking Lambda including a 191 ms handler. The local bridge serializes all roles. The first Lambda report was 1,624 ms, separate from this warm request.

SAM-only polling now waits 4.5 s after a read instead of 2 s. This can delay passive updates. The corrected test starts at Schedule closure and waits for approval removal, a changed first leg and a visible review button without another plan. screens58.log measured 440 ms. sam58final.log (sam-8093-20261218-180426-45220) measured 6.101 s including approval dialog automation and refresh. Schedule f053332f-6642-487f-ae3c-25d50d2833e1 waited 318 ms and invoked for 1,633 ms including 296 ms of handler time. Three subsequent GETs each occupied the bridge for 1.28–1.36 s. Initial Lambda duration was 1,383 ms. Volunteer 02 entry changed from 9.658 to 4.543 s and offline sync from 6.440 to 6.474 s. These are individual observations under variable local load. No comparable old end-to-end route timer exists. Both SAM sessions completed and cleaned up. No managed AWS performance claim.

## Regression and presentation

- browser58a/b passed receipt independent of help, two queued operations, reload, synchronization, dropped success replay, stale conflicts, session isolation, keyboard map selection, simulated GPS consent, denial and revocation, synthetic speech callbacks and local preview failure. No audible or real location observations.
- screens58 passed at 360, 390, 1280, 1366 and 1440 CSS pixels including control names, overflow and map controls. The Delhi drill kept eight stops and changed the first distance from 1,042 to 1,198 m. Approval was withdrawn and Volunteer 02 received Blankets after withdrawal and reapproval. Browser dialogs were auto-accepted. This tests the human approval gate only. Independent safety review remains outstanding.
- restore58.log recorded 500 synthetic households and 16 independently validated primary stops at revisions 5 and 8 in 9c00a30f-917c-47f3-a6b4-b5125d383cae. A new Lambda container restored DynamoDB Local revision 8 in 43deec07-7374-4ebd-a733-d02e7125e6bf. Direct invocation and test authentication only.
- Reviewed the 34 Experience57 frames. Kept the welcome artwork, centered personal screens and 220 ms motion preference dependent reveal. Moved travel assumptions under a disclosure. Private evidence/private/Release58.html contains 36 product58 rehearsal frames and two extra reduced-motion welcome views. motion58.log verified no hero animation or width overflow at 360 and 1440. No full accessibility certification.
- Guide tests covered role suggestions, typed paraphrases, navigation, fallback, offline guidance and absence of writes at 360 and 1440. Deterministic English matching uses role state and curated text. Cached state suppresses snapshot answers. Disable with ?noGuide or VITE_GUIDE=off. No model or Hindi assistant. The separate Hindi warning remains a draft.

## Reproducibility and release boundary

public58.log and clean58.log passed the offline public smoke test. A tracked b8433a5 archive used offline npm ci, the existing compatible Python environment and unit58.log (78 passed, Starlette deprecation warning). Archive CSS initially grew to 75.38 kB. Explicit Tailwind sources restored 37.08 kB. Archive and working production CSS and JS matched by SHA-256 after the fix. build58final.log retains the lucide directive warning. Ruff, mypy, Prettier, TypeScript, polling checks, uv pip check and Delhi digest passed. npm58.log and pip58.log returned no known vulnerabilities for the audited dependencies. No OS, base image or exhaustive security clearance.

The browser notice file was generated, native notices inventoried privately (notices58.log) and ODbL attribution retained. Keep the [data terms](../data/README.md) and [dependency inventory](../docs/ATTRIBUTION.md). No project-wide source license was selected or binary redistribution approved. Verification-only Actions use read-only contents and have not run on GitHub. scan58.log at e2445d1 covered 84 commits and found historical personal email and 17 historical evidence paths. No other pattern hits. Keep private pending participant authorization. No rewrite, push, deployment, send or video.

[Original acceptance](../docs/CLOSURE.md) remains 8 PASS, 19 PARTIAL, 0 FAIL of 27 mandatory. F13 OPTIONAL_NOT_BUILT, F14 and F30 PARTIAL. [Prior Motorola evidence](motorola55.md) stands. Remaining physical checks deferred and unverified. No independent language, safety or assistant review claimed.
