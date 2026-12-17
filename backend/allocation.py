"""Bounded route-column selection. CP-SAT selects one feasible tour per worker."""

import time
from dataclasses import dataclass
from itertools import pairwise

import networkx as nx
from ortools.sat.python import cp_model


@dataclass(frozen=True)
class Worker:
    node: int
    now: int
    home: int
    end: int = 7200
    capacity: int = 8
    skills: frozenset = frozenset({"visit"})
    available: bool = True
    frozen: tuple = ()
    zones: frozenset = frozenset({"drill"})


def eligible(row, w):
    return (
        row.get("active", True)
        and row.get("consent", True)
        and row.get("safe", True)
        and row.get("skill", "visit") in w.skills
        and row.get("zone", "drill") in w.zones
    )


def extend(travel, w, node, t, r):
    if (
        not w.available
        or not eligible(r, w)
        or r.get("service", 180) <= 0
        or r["node"] not in travel.g
    ):
        return None
    seconds = travel.seconds(node, r["node"])
    finish = max(t + seconds, r.get("opens", 0)) + r.get("service", 180)
    if finish > r["deadline"] or finish + travel.back(r["node"], w.home) > w.end:
        return None
    return finish, seconds


def validate(g, workers, rows, routes):
    """Replay actual edges, independently of the matrix and solver."""
    if len(routes) != len(workers):
        return False
    seen = set()
    for w, route in zip(workers, routes, strict=True):
        if (
            len(route) > w.capacity
            or (route and not w.available)
            or tuple(x["id"] for x in route[: len(w.frozen)]) != w.frozen
        ):
            return False
        node, t = w.node, w.now
        for leg in route:
            i = leg["id"]
            if i in seen or i not in rows:
                return False
            seen.add(i)
            r = rows[i]
            if (
                not all(r.get(k, True) for k in ("active", "consent", "safe"))
                or r.get("zone", "drill") not in w.zones
                or r.get("skill", "visit") not in w.skills
            ):
                return False
            p = leg["path"]
            if (
                r.get("service", 180) <= 0
                or not p
                or node not in g
                or p[0] != node
                or p[-1] != r["node"]
                or not nx.is_path(g, p)
            ):
                return False
            duration = sum(g[a][b]["seconds"] for a, b in pairwise(p))
            if leg.get("seconds") != duration:
                return False
            t = max(t + duration, r.get("opens", 0)) + r.get("service", 180)
            if t != leg["finish"] or t > r["deadline"]:
                return False
            node = r["node"]
        if route:
            try:
                back = nx.shortest_path_length(g, node, w.home, weight="seconds")
            except nx.NetworkXNoPath:
                return False
            if t + back > w.end:
                return False
    return True


def changes(previous, current):
    old = {i: (k, j) for k, seq in enumerate(previous) for j, i in enumerate(seq)}
    pairs = [
        (old[i], (k, j))
        for k, seq in enumerate(current)
        for j, i in enumerate(seq)
        if i in old
    ]
    return sum(a[0] != b[0] for a, b in pairs), sum(a[1] != b[1] for a, b in pairs)


def solve(travel, workers, rows, previous=(), mode="solver", budget=1.0, penalty=120):
    start = time.perf_counter()
    fixed = [i for w in workers for i in w.frozen]
    if len(set(fixed)) != len(fixed):
        raise ValueError("Duplicate commitment")
    old = {i: (k, j) for k, seq in enumerate(previous) for j, i in enumerate(seq)}

    def build(strategy, rotation):
        remaining = set(rows) - set(fixed)
        tours = []
        for k in range(len(workers)):
            idx = (k + rotation) % len(workers)
            w = workers[idx]
            node, t = w.node, w.now
            tour = []
            for j in range(w.capacity):
                if j < len(w.frozen):
                    i = w.frozen[j]
                    result = extend(travel, w, node, t, rows[i]) if i in rows else None
                    if not result:
                        raise ValueError("Commitment requires review")
                else:
                    if not w.available or strategy == "broadcast":
                        break

                    def rank(i, node=node, idx=idx, j=j):
                        r = rows[i]
                        if strategy == "fcfs":
                            return (i,)
                        sec = travel.seconds(node, r["node"])
                        if strategy == "nearest":
                            return sec, i
                        cost = sec + penalty * int(i in old and old[i] != (idx, j))
                        return (
                            -int(bool(r.get("help"))),
                            -(r["score"] if strategy == "priority" else 0),
                            cost,
                            r["deadline"],
                            i,
                        )

                    for i in sorted(remaining, key=rank):
                        result = extend(travel, w, node, t, rows[i])
                        if result:
                            break
                    else:
                        break
                    remaining.remove(i)
                t, seconds = result
                node = rows[i]["node"]
                tour.append((i, t, seconds))
            tours.append(tour)
        return tours[-rotation:] + tours[:-rotation] if rotation else tours

    def expand(tours):
        routes = []
        for w, tour in zip(workers, tours, strict=True):
            node = w.node
            route = []
            for i, t, seconds in tour:
                path = travel.path(node, rows[i]["node"])
                route.append({"id": i, "finish": t, "path": path, "seconds": seconds})
                node = rows[i]["node"]
            routes.append(route)
        return routes

    fallback = build("priority" if mode == "solver" else mode, 0)
    routes = expand(fallback)
    if not validate(travel.g, workers, rows, routes):
        raise ValueError("Fallback rejected")
    status = mode
    if mode == "solver":
        choices = [
            fallback,
            build("urgent-nearest", 0),
            build("priority", len(workers) // 2),
            build("urgent-nearest", len(workers) // 2),
            build("broadcast", 0),
        ]
        model = cp_model.CpModel()
        picks = []
        visits: dict[int, list] = {}
        objective = []
        # One score point dominates all possible travel and stability costs.
        scale = 1 + sum(w.end + penalty * w.capacity for w in workers)
        urgent = 1 + sum(r["score"] for r in rows.values())
        for k, w in enumerate(workers):
            group = []
            for m, opt in enumerate(choices):
                x = model.new_bool_var(f"tour_{k}_{m}")
                group.append(x)
                model.add_hint(x, int(m == 0))
                for j, (i, _, sec) in enumerate(opt[k]):
                    visits.setdefault(i, []).append(x)
                    benefit = rows[i]["score"] + urgent * bool(rows[i].get("help"))
                    objective.append(
                        x
                        * (
                            benefit * scale
                            - sec
                            - penalty * int(i in old and old[i] != (k, j))
                        )
                    )
                if opt[k]:
                    objective.append(
                        -x * travel.back(rows[opt[k][-1][0]]["node"], w.home)
                    )
            model.add_exactly_one(group)
            picks.append(group)
        for group in visits.values():
            model.add_at_most_one(group)
        model.maximize(sum(objective))
        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = budget
        solver.parameters.num_search_workers = 1
        result = solver.solve(model)
        status = "validated greedy fallback"
        if result in (cp_model.FEASIBLE, cp_model.OPTIMAL):
            selected = [
                next(choices[m][k] for m, x in enumerate(group) if solver.value(x))
                for k, group in enumerate(picks)
            ]
            candidate = expand(selected)
            if validate(travel.g, workers, rows, candidate):
                routes = candidate
                status = "CP-SAT route selection"
    ids = [[x["id"] for x in route] for route in routes]
    missed = sorted(set(rows) - {i for seq in ids for i in seq})
    return {
        "routes": routes,
        "engine": status,
        "unassigned": missed,
        "urgent_unassigned": [i for i in missed if rows[i].get("help")],
        "churn": changes(previous, ids),
        "elapsed": time.perf_counter() - start,
    }
