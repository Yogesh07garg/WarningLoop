"""Run via stdin in a network-disabled Linux Lambda image."""

import random
import resource
import signal
import sys
import time

if __name__ == "__main__":
    number = int(sys.argv[1])
    n = 1000
    real = True
    print("seed", number, "cold start", flush=True)
    signal.alarm(25)
    start = time.perf_counter()
    import networkx as nx

    from backend.allocation import Worker, solve, validate
    from backend.drill import priority, seed
    from backend.roads import Travel, delhi

    g = delhi()
    rng = random.Random(number)
    nodes = sorted(max(nx.strongly_connected_components(g), key=len))
    home = nodes[0]
    rows = {r["id"]: r for r in seed(number, n)["rows"]}
    for r, node in zip(
        rows.values(),
        rng.sample(nodes[1:], n) if real else rng.choices(nodes, k=n),
        strict=True,
    ):
        r.update(node=node, ack=False, help=["Blankets"] if r["id"] % 47 == 0 else [])
        priority(r, 0)
    workers = [Worker(home, 0, home, capacity=16) for _ in range(12)]
    travel = Travel(g)
    result = solve(travel, workers, rows, budget=1.0)
    assert validate(g, workers, rows, result["routes"])
    print(
        "elapsed",
        time.perf_counter() - start,
        "matrix",
        travel.matrix_s,
        "peak KiB",
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "assigned",
        n - len(result["unassigned"]),
        "urgent missed",
        len(result["urgent_unassigned"]),
        flush=True,
    )
