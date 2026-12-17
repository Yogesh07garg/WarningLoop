"""One interpreter per static method, no private geometry in output."""

import itertools
import json
import platform
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

MODES = ("broadcast", "fcfs", "nearest", "priority", "solver")


def child(real, n, seed, mode):
    from tests import measure

    def record(**row):
        if "violations" in row:
            # Preserve solver output and validation metrics, never raw paths.
            if sys.platform == "linux":
                import resource

                row["peak_process_bytes"] = (
                    resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
                )
            row.pop("schedule")
            row.pop("selected_scores")
            print(json.dumps(row), flush=True)

    measure.log = record
    graph = measure.delhi() if real else measure.graph(False)
    measure.measure(graph, n, seed, real, (mode,), dynamic=False)


def run(path):
    if sys.platform == "linux":
        memory = Path("/sys/fs/cgroup/memory.max")
        ram = (
            int(memory.read_text())
            if memory.exists() and memory.read_text().strip().isdigit()
            else None
        )
    else:
        import psutil

        ram = psutil.virtual_memory().total

    with path.open("x", encoding="utf8") as out:

        def emit(**data):
            print(json.dumps(data), file=out, flush=True)

        emit(
            start=datetime.now(UTC).isoformat(),
            platform=platform.platform(),
            cpu=platform.processor(),
            ram=ram,
            python=platform.python_version(),
        )
        for repeat, real, n, seed in itertools.product(
            range(2), (False, True), (100, 500, 1000), (17, 42, 91)
        ):
            for mode in MODES if repeat == 0 else reversed(MODES):
                start = time.perf_counter()
                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "tests.cold_matrix",
                        str(int(real)),
                        str(n),
                        str(seed),
                        mode,
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                row = json.loads(result.stdout)
                assert row["violations"] == 0 and row["peak_process_bytes"] > 0
                assert row["scheduled"] + row["deadline_misses"] == n
                emit(**row, repeat=repeat, wall_s=time.perf_counter() - start)
        emit(end=datetime.now(UTC).isoformat())


if __name__ == "__main__":
    if len(sys.argv) == 2:
        run(Path(sys.argv[1]))
    else:
        child(bool(int(sys.argv[1])), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
