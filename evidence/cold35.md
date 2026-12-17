# cold35 and linux35 · F20 · 17–18 December 2026

[Windows raw](cold35.jsonl) · [Linux raw](linux35.jsonl) · [Mean, range, p50, p95 and memory](cold35-tables.md) · [FCFS retests](cold35-retest.jsonl)

Two passes in opposite order per environment. Each launches a fresh Python interpreter and cold Travel cache for every method, graph, size and seed. 5 methods × grid and hash-verified Delhi × 100/500/1000 tasks × seeds 17/42/91 × 2 passes = 180 per environment. tests.measure reconstructs identical synthetic tasks, directed costs and 12 workers per case. The independent backend.allocation.validate replays edges, time, eligibility, uniqueness, frozen commitments and return limits before a result is emitted. Report script verifies exact coverage, accounting and measured memory. All 360 results passed these checks. Full paths and private source data excluded. Hardware and UTC bounds are on the first and last lines.

Each table cell summarizes six observations. Range in brackets. Nearest-rank p95 equals the maximum with six observations. elapsed includes solver construction and matrix work. wall_s additionally includes interpreter startup, graph and reporting. OS file caches and other desktop workload are uncontrolled. Process peak is Windows peak working set or Linux ru_maxrss converted from KiB. Two Windows FCFS 1000 Delhi wall times were 7148.577 s (91, pass zero) and 5204.538 s (42, pass one). Cause unverified. Both retained, without replacement. Separate retests took 6.011 and 5.818 s. Never use these data to assert a hosted latency guarantee.

Delhi 1000 on both systems averaged 192 visits and 5840 weighted points for nearest, 174.33 and 11983.33 for priority, 177.67 and 12056.67 for constrained. Linux mean solver duration 12.082 s versus priority 2.381 s. The solver gets a one-second CP search allowance in addition to candidate construction. Other methods have no CP phase. This is a comparison of implemented strategies with unequal runtime. No claim of optimality. Broadcast does no visits. Raw simulated_receipts counts modeled route finishes only. Human acknowledgement rates are unknown and no contact equals proof of safety.

Dynamic companion [guard01](guard01.jsonl), python scripts/paired.py evidence/guard01.jsonl, 18 paired snapshots. Raising penalty from zero to 240 changed worker switches from 1499 to 1554, sequence changes 1805 to 1776, dropped 196 to 225, weight 135300 to 135350 and travel 642534 to 660595 s. Mixed outcome. Preserve paired19 and prior timing regressions separately.

## Reproduction from root, new output names only

Use Python 3.12, installed requirements and the verified private road input. Windows ran python -m tests.cold_matrix evidence/cold35.jsonl. For retests run python -m tests.cold_matrix 1 1000 SEED fcfs and time the entire command. Linux used cached roads06 image ea19dbaff77e with the benchmark and current backend mounted read-only. Linux run used one CPU and 1 GiB, no AWS. Keep the private image local. Run the following in PowerShell with an empty output directory.

~~~powershell
docker run --rm --pull never --network none --memory 1g --memory-swap 1g --cpus 1 --read-only --tmpfs /tmp --mount "type=bind,source=$PWD/backend,target=/var/task/backend,readonly" --mount "type=bind,source=$PWD/tests,target=/var/task/tests,readonly" --mount "type=bind,source=$PWD/.local/linux35,target=/out" --entrypoint python warningloop:roads06 -m tests.cold_matrix /out/linux35.jsonl
~~~

Copy output linux35.jsonl to evidence only after checking completion and avoiding overwrites. python scripts/cold_report.py regenerates the tables. No hosted Lambda timings inferred.
