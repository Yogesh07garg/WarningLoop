"""Summarize the retained cold-cache run without changing the measurement file."""

import json
import statistics as st
from pathlib import Path

data = list(
    map(
        json.loads,
        Path("evidence/roads02.jsonl").read_text(encoding="utf-8-sig").splitlines(),
    )
)
assert "end" in data[-1]
out = [
    "# roads02 · Cold distance caches",
    "",
    "Run with python -m tests.measure and redirect to a fresh file. This report reads evidence/roads02.jsonl. Times include candidate generation, travel and validation, with a fresh Travel per method. One process, fixed method order. Memory is the cumulative peak working set, not incremental per method. A deadline miss means a pending task with no scheduled on-time completion. All households begin unconfirmed. Broadcast models no outreach and no spontaneous receipts. These are synthetic schedules, never observed contact outcomes.",
    "",
    "## Replanning totals over nine grid snapshots",
    "",
    "|Cost per change|Shared|Dropped|Switches|Sequence changes|Urgent scheduled|Weighted|Misses|Unresolved 50+|Travel s|Runtime s|",
    "|---|---|---|---|---|---|---|---|---|---|---|",
]
for p in (0, 240):
    rows = [r for r in data if r.get("penalty") == p]
    assert len(rows) == 9 and all(not r["urgent_missed"] for r in rows)
    values = [
        p,
        sum(r["common"] for r in rows),
        sum(r["dropped"] for r in rows),
        *[sum(r["churn"][i] for r in rows) for i in (0, 1)],
        *[
            round(sum(r[k] for r in rows), 4)
            for k in (
                "urgent_completed",
                "weighted_completed",
                "deadline_misses",
                "unresolved_50",
                "travel_s",
                "seconds",
            )
        ],
    ]
    out.append("|" + "|".join(map(str, values)) + "|")
out.extend(
    [
        "",
        "Switches only count retained jobs. A job may change both position and volunteer. Frozen jobs cannot move. The 240 setting also changes candidate construction. The observed change cannot be attributed to CP-SAT alone. All 91 urgent jobs scheduled in both arms. Higher stability cost five visits and 7,020 seconds of modeled travel, while improving weighted coverage by 110 points. Runtime differences are too small to establish a speed advantage. Fixed synthetic grid links have seconds only.",
        "",
        "## Static scenarios",
        "",
        "Mean [range] over seeds 17, 42 and 91 for each row. All 90 schedules and 18 replans passed hard replay. Delhi instances use independent samples from a single strongly connected component. Separate closure and isolation checks. Grid times assume 90 seconds per edge. No traffic or turn-relation modeling. The solver selects among feasible tours with bounded search.",
        "",
        "|Map|N|Method|Scheduled|High unresolved|Weighted|Travel s|Runtime s|",
        "|---|---|---|---|---|---|---|---|",
    ]
)
for real in (False, True):
    for n in (100, 500, 1000):
        for mode in ("broadcast", "fcfs", "nearest", "priority", "solver"):
            rows = [
                r
                for r in data
                if r.get("mode") == mode and r["real"] == real and r["n"] == n
            ]
            assert len(rows) == 3
            cells = []
            for k in (
                "scheduled",
                "unresolved_50",
                "weighted_completed",
                "travel_s",
                "elapsed",
            ):
                v = [r[k] for r in rows]
                cells.append(f"{st.mean(v):.3f} [{min(v):.3f}–{max(v):.3f}]")
            out.append(
                "|"
                + ("Delhi" if real else "Grid")
                + f"|{n}|{mode}|"
                + "|".join(cells)
                + "|"
            )
out.append(
    f"\nProcess peak {max(r.get('peak_process_bytes', 0) for r in data) / 2**20:.1f} MiB. Each road sample includes per-destination ID, path edge count and travel seconds. See raw file for worker schedules, dispersion, metres, elapsed times and urgent omissions."
)
Path("docs/TRADEOFFS.md").write_text("\n".join(out) + "\n", encoding="utf8")
