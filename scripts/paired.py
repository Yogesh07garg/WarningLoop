"""Summarize paired replans without conflating dropped and retained tasks."""

import json
import sys
from pathlib import Path

records = [json.loads(line) for line in Path(sys.argv[1]).read_text().splitlines()]
assert "end" in records[-1]
runs = [r for r in records if "violations" in r]
assert len(runs) == 126 and not any(r["violations"] for r in runs)
pairs = {}
for r in runs:
    if r.get("dynamic"):
        key = ("Delhi" if r["real"] else "Grid", r["n"], r["seed"])
        pairs.setdefault(key, {})[r["penalty"]] = r
assert len(pairs) == 18
fields = (
    "worker_changes",
    "slot_changes",
    "dropped",
    "common",
    "weighted_completed",
    "travel_s",
)
print("|Graph / size / seed|Switches|Slot changes|Dropped|Common|Weight|Travel s|")
print("|---|---:|---:|---:|---:|---:|---:|")


def report(name, group):
    print(
        "|"
        + name
        + "|"
        + "|".join(
            " / ".join(str(sum(p[c][field] for p in group)) for c in (0, 240))
            for field in fields
        )
        + "|"
    )


for key, pair in sorted(pairs.items()):
    report(" ".join(map(str, key)), [pair])
report("Total", pairs.values())
print()
print(
    "Longest replan in seconds",
    round(max(r["seconds"] for r in runs if r.get("dynamic")), 3),
)
