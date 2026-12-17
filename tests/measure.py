"""Run from root with python -m tests.measure."""

import json
import random
import statistics
import time
from dataclasses import replace
from itertools import pairwise

import networkx as nx

from backend.allocation import Worker, solve, validate
from backend.drill import graph, priority, seed
from backend.roads import DIGEST, Travel, block, delhi


def log(**record):
    print(json.dumps(record), flush=True)


def measure(g, n, number, real=False):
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
        distances = nx.single_source_dijkstra_path_length(g, home, weight="seconds")
        assert all(r["node"] in distances for r in rows.values())
        log(
            source=DIGEST,
            nodes=len(g),
            edges=g.size(),
            destinations=n,
            max_seconds=max(distances[r["node"]] for r in rows.values()),
            seconds=time.perf_counter() - start,
        )
    for mode in ["broadcast", "fcfs", "nearest", "priority", "solver"]:
        result = solve(travel, workers, rows, mode=mode)
        routes = result.pop("routes")
        assert validate(g, workers, rows, routes)
        missed = result.pop("unassigned")
        log(
            real=real,
            n=n,
            seed=number,
            mode=mode,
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
            **result,
        )
    if real:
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
        result = solve(travel, workers, rows, old, penalty=penalty)
        assert validate(g, workers, rows, result["routes"])
        log(
            dynamic=True,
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
                log(oneway=d["edge"], alternate_edges=len(path) - 1, isolated=True)
                break
    else:
        raise AssertionError("No alternate")
    measure(g, 1000, 17, True)
