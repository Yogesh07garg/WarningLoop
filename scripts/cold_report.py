"""Verify exact input coverage before accepting either cold matrix."""

import itertools
import json
from math import ceil
from pathlib import Path
from statistics import mean, median

MODES = ("broadcast", "fcfs", "nearest", "priority", "solver")


def stats(values):
    values = sorted(values)
    return f"{mean(values):.3f} [{values[0]:.3f}, {values[-1]:.3f}]"


def report(path):
    data = list(map(json.loads, path.read_text().splitlines()))
    assert "start" in data[0] and "end" in data[-1]
    rows = data[1:-1]
    expected = set(
        itertools.product((False, True), (100, 500, 1000), (17, 42, 91), MODES, (0, 1))
    )
    actual = {(r["real"], r["n"], r["seed"], r["mode"], r["repeat"]) for r in rows}
    assert expected == actual and len(actual) == len(rows)
    for row in rows:
        assert row["violations"] == 0 and row["peak_process_bytes"] > 0
        assert row["assigned"] == row["scheduled"] == sum(row["workload"])
        assert row["assigned"] + row["deadline_misses"] == row["n"]
        assert row["elapsed"] <= row["wall_s"]
        if row["mode"] == "broadcast":
            assert row["assigned"] == 0
    print("##", path.name)
    print()
    print("|Graph|Size|Method|Scheduled|Weighted|Solve s|p50 / p95 s|Peak MiB|")
    print("|---|---:|---|---:|---:|---:|---:|---:|")
    for real, n, mode in itertools.product((False, True), (100, 500, 1000), MODES):
        group = [r for r in rows if (r["real"], r["n"], r["mode"]) == (real, n, mode)]
        secs = sorted(r["elapsed"] for r in group)
        percentile = secs[ceil(0.95 * len(secs)) - 1]
        print(
            "|"
            + "|".join(
                [
                    "Delhi" if real else "Grid",
                    str(n),
                    mode,
                    stats(r["assigned"] for r in group),
                    stats(r["weighted"] for r in group),
                    stats(secs),
                    f"{median(secs):.3f} / {percentile:.3f}",
                    stats(r["peak_process_bytes"] / 2**20 for r in group),
                ]
            )
            + "|"
        )
    print()


if __name__ == "__main__":
    for name in ("cold35", "linux35"):
        report(Path("evidence", name + ".jsonl"))
