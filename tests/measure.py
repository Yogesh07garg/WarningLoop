"""Run from root with python -m tests.measure."""

import hashlib
import json
import platform
import random
import statistics
import time
from dataclasses import replace
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path

import networkx as nx

try:
    import psutil
except ModuleNotFoundError:
    psutil = None  # Lambda image excludes desktop telemetry.

from backend.allocation import Worker, solve, validate
from backend.drill import graph, priority, seed
from backend.roads import SOURCE, Travel, block, delhi


def log(**record):
    print(json.dumps(record), flush=True)


def metrics(g, rows, workers, routes, old=()):
    completed = {x["id"] for route in routes for x in route}
    before = {i for route in old for i in route}
    missing = set(rows) - completed
    meters = 0.0
    seconds = 0
    for w, route in zip(workers, routes, strict=True):
        if not route:
            continue
        paths = [x["path"] for x in route] + [
            nx.shortest_path(g, route[-1]["path"][-1], w.home, weight="seconds")
        ]
        for path in paths:
            for a, b in pairwise(path):
                meters += g[a][b].get("meters", 0)
                seconds += g[a][b]["seconds"]
    previous = {i: (k, j) for k, r in enumerate(old) for j, i in enumerate(r)}
    current = {x["id"]: (k, j) for k, r in enumerate(routes) for j, x in enumerate(r)}
    return {
        "worker_changes": sum(
            previous[i][0] != current[i][0] for i in before & completed
        ),
        "slot_changes": sum(previous[i] != current[i] for i in before & completed),
        "common": len(before & completed),
        "dropped": len(before - completed),
        "new": len(completed - before),
        "scheduled": len(completed),
        "deadline_misses": len(missing),
        "urgent_completed": sum(bool(rows[i]["help"]) for i in completed),
        "weighted_completed": sum(rows[i]["score"] for i in completed),
        "unresolved_50": sum(rows[i]["score"] >= 50 for i in missing),
        "travel_s": seconds,
        "travel_m": round(meters, 2)
        if "meters" in next(iter(g.edges(data=True)))[2]
        else None,
        "workload": [len(r) for r in routes],
        "peak_process_bytes": getattr(psutil.Process().memory_info(), "peak_wset", None)
        if psutil
        else None,
        "schedule": [[x["id"] for x in route] for route in routes],
    }


def measure(
    g,
    n,
    number,
    real=False,
    modes=("broadcast", "fcfs", "nearest", "priority", "solver"),
    budget=1.0,
    dynamic=True,
):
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
    if real:
        start = time.perf_counter()
        distances, paths = nx.single_source_dijkstra(g, home, weight="seconds")
        checked = []
        for r in rows.values():
            dest = r["node"]
            path = paths[dest]
            assert path[0] == home and path[-1] == dest and nx.is_path(g, path)
            assert sum(g[a][b]["seconds"] for a, b in pairwise(path)) == distances[dest]
            checked.append([dest, len(path) - 1, distances[dest]])
        log(seed=number, verified_paths=checked)
        assert all(r["node"] in distances for r in rows.values())
        log(
            source=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            nodes=len(g),
            edges=g.size(),
            destinations=n,
            max_seconds=max(distances[r["node"]] for r in rows.values()),
            seconds=time.perf_counter() - start,
        )
    for mode in modes:
        matrix = Travel(g)
        result = solve(matrix, workers, rows, mode=mode, budget=budget)
        routes = result.pop("routes")
        assert validate(g, workers, rows, routes)
        missed = result.pop("unassigned")
        log(
            selected_scores=[rows[x["id"]]["score"] for route in routes for x in route],
            matrix_s=matrix.matrix_s,
            real=real,
            n=n,
            seed=number,
            mode=mode,
            cp_limit_s=budget if mode == "solver" else 0,
            simulated_receipts={
                str(t): sum(x["finish"] <= t for tour in routes for x in tour)
                for t in range(0, 7201, 600)
            },
            assigned=n - len(missed),
            high_unresolved=sum(rows[i]["score"] >= 50 for i in missed),
            weighted=sum(rows[x["id"]]["score"] for route in routes for x in route),
            workload_sd=statistics.pstdev(map(len, routes)),
            travel_with_return=sum(
                sum(x["seconds"] for x in route)
                + travel.back(rows[route[-1]["id"]]["node"], home)
                for route in routes
                if route
            ),
            violations=0,
            **metrics(g, rows, workers, routes),
            **result,
        )
    if not dynamic:
        return
    old = [[x["id"] for x in seq] for seq in routes]
    for k, route in enumerate(routes):
        if len(route) > 1:
            first = route[0]
            workers[k] = replace(
                workers[k],
                node=rows.pop(first["id"])["node"],
                now=first["finish"],
                capacity=15,
                frozen=(route[1]["id"],),
            )
            old[k] = old[k][1:]
    candidates = set(rows) - {i for seq in old for i in seq}
    if candidates:
        urgent = min(candidates)
        rows[urgent].update(help=["Heating"], deadline=7200)
        priority(rows[urgent], 0)
    for penalty in (0, 240):
        result = solve(Travel(g), workers, rows, old, penalty=penalty)
        assert validate(g, workers, rows, result["routes"])
        log(
            dynamic=True,
            real=real,
            **metrics(g, rows, workers, result["routes"], old),
            seed=number,
            n=n,
            penalty=penalty,
            churn=result["churn"],
            urgent_missed=result["urgent_unassigned"],
            seconds=result["elapsed"],
            frozen=sum(bool(w.frozen) for w in workers),
            violations=0,
        )


if __name__ == "__main__":
    log(
        start=datetime.now(UTC).isoformat(),
        platform=platform.platform(),
        cpu=platform.processor(),
        ram=psutil.virtual_memory().total,
        code=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    )
    for n in (100, 500, 1000):
        for number in (17, 42, 91):
            measure(graph(False), n, number)
    g = delhi()
    for a, b, d in g.edges(data=True):
        if d["oneway"] and not g.has_edge(b, a):
            alt = block(g, (a, b))
            if nx.has_path(alt, a, b):
                path = nx.shortest_path(alt, a, b, weight="seconds")
                assert (a, b) not in pairwise(path)
                isolated = g.copy()
                isolated.remove_edges_from(list(isolated.in_edges(b)))
                assert not nx.has_path(isolated, a, b)
                assert (
                    g.has_edge(a, b)
                    and block(g, None).has_edge(a, b)
                    and not alt.has_edge(a, b)
                )
                log(oneway=d["edge"], alternate_edges=len(path) - 1, isolated=True)
                break
    else:
        raise AssertionError("No alternate")
    for n in (100, 500, 1000):
        for number in (17, 42, 91):
            measure(g, n, number, True)
    log(end=datetime.now(UTC).isoformat())
