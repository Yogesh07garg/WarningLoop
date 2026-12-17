"""Offline Linux Lambda-image replay of the slowest paired19 scenario."""

import resource
import time


def run():
    start = time.perf_counter()
    from tests import measure

    def record(**row):
        if "violations" in row:
            print(
                "penalty",
                row.get("penalty", "initial"),
                "solver_s",
                round(row["seconds"] if row.get("dynamic") else row["elapsed"], 3),
                "validated",
                row["violations"] == 0,
                "peak_KiB",
                resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                "cumulative_s",
                round(time.perf_counter() - start, 3),
                flush=True,
            )

    measure.log = record
    graph = measure.delhi()
    print(
        "cold imports and graph seconds",
        round(time.perf_counter() - start, 3),
        flush=True,
    )
    measure.measure(graph, 1000, 91, real=True, modes=("solver",))


if __name__ == "__main__":
    run()
