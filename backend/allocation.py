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


def insertion(travel, workers, rows, fixed):
    """Replay each possible position after commitments, including waiting and return."""
    pending = sorted(
        set(rows) - {leg[0] for tour in fixed for leg in tour},
        key=lambda i: (
            not rows[i].get("help"),
            -rows[i]["score"],
            rows[i]["deadline"],
            i,
        ),
    )
    tours = [list(tour) for tour in fixed]
    for i in pending:
        best = None
        for k, w in enumerate(workers):
            tour = tours[k]
            if not w.available or len(tour) >= w.capacity or not eligible(rows[i], w):
                continue
            for j in range(len(w.frozen), len(tour) + 1):
                node = w.node if not j else rows[tour[j - 1][0]]["node"]
                t = w.now if not j else tour[j - 1][1]
                trial = tour[:j]
                for key in [i] + [leg[0] for leg in tour[j:]]:
                    result = extend(travel, w, node, t, rows[key])
                    if not result:
                        break
                    t, seconds = result
                    node = rows[key]["node"]
                    trial.append((key, t, seconds))
                else:
                    old_return = (
                        travel.back(rows[tour[-1][0]]["node"], w.home) if tour else 0
                    )
                    delta = (
                        sum(x[2] for x in trial)
                        + travel.back(node, w.home)
                        - sum(x[2] for x in tour)
                        - old_return
                    )
                    rank = (delta, t, k, j)
                    if best is None or rank < best[0]:
                        best = (rank, trial)
        if best:
            tours[best[0][2]] = best[1]
    return tours


def relocate(travel, workers, rows, tours):
    """One best directed relocation per tour. Preserve coverage and frozen prefixes."""
    improved: list[list] = []
    for worker, tour in zip(workers, tours, strict=True):
        if not tour:
            improved.append([])
            continue

        def cost(seq, worker=worker):
            return sum(x[2] for x in seq) + travel.back(
                rows[seq[-1][0]]["node"], worker.home
            )

        best = tour
        movable = range(len(worker.frozen), len(tour))
        for src in movable:
            for dst in movable:
                if src == dst:
                    continue
                order = [x[0] for x in tour]
                order.insert(dst, order.pop(src))
                trial = []
                t, node = worker.now, worker.node
                for i in order:
                    result = extend(travel, worker, node, t, rows[i])
                    if not result:
                        break
                    t, seconds = result
                    node = rows[i]["node"]
                    trial.append((i, t, seconds))
                else:
                    if cost(trial) < cost(best):
                        best = trial
        improved.append(best)
    return improved


def reason(travel, workers, r):
    if r["node"] not in travel.g:
        return "outside road graph"
    if r.get("service", 180) <= 0:
        return "invalid service duration"
    pool = [w for w in workers if w.available]
    if not pool:
        return "no available volunteer"
    pool = [w for w in pool if eligible(r, w)]
    if not pool:
        return "eligibility or safety restriction"
    pool = [w for w in pool if w.capacity > len(w.frozen)]
    if not pool:
        return "no remaining capacity"
    arrivals = [(w, travel.seconds(w.node, r["node"])) for w in pool]
    finishes = [
        (w, max(w.now + d, r.get("opens", 0)) + r.get("service", 180))
        for w, d in arrivals
        if d < 10**9
    ]
    if not finishes:
        return "unreachable"
    if all(t > r["deadline"] for w, t in finishes):
        return "deadline or opening window"
    if all(
        t > r["deadline"] or t + travel.back(r["node"], w.home) > w.end
        for w, t in finishes
    ):
        return "return or shift limit"
    return "not selected within candidate routes"


def solve(travel, workers, rows, previous=(), mode="solver", budget=1.0, penalty=120):
    start = time.perf_counter()
    fixed = [i for w in workers for i in w.frozen]
    if len(set(fixed)) != len(fixed):
        raise ValueError("Duplicate commitment")
    old = {i: (k, j) for k, seq in enumerate(previous) for j, i in enumerate(seq)}

    def build(strategy, rotation, stability=penalty):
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
                        cost = sec + stability * int(i in old and old[i] != (idx, j))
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
        commitments = build("broadcast", 0)
        choices = [
            fallback,
            build("urgent-nearest", 0),
            build("priority", len(workers) // 2),
            build("urgent-nearest", len(workers) // 2),
            commitments,
            relocate(travel, workers, rows, fallback),
            insertion(travel, workers, rows, commitments),
        ]
        # Keep the zero-cost candidate pool available when stability is enabled.
        # Otherwise a local ranking change can remove a globally better tour.
        if old and penalty:
            baseline = build("priority", 0, 0)
            choices.extend(
                [
                    baseline,
                    build("urgent-nearest", 0, 0),
                    build("priority", len(workers) // 2, 0),
                    build("urgent-nearest", len(workers) // 2, 0),
                    relocate(travel, workers, rows, baseline),
                ]
            )
        model = cp_model.CpModel()
        picks = []
        visits: dict[int, list] = {}
        objective = []
        # One score point dominates all possible travel and stability costs.
        scale = 1 + sum(w.end + penalty * w.capacity for w in workers)
        urgent = 1 + sum(r["score"] for r in rows.values())
        fallback_value = 0
        for k, w in enumerate(workers):
            group = []
            for m, opt in enumerate(choices):
                x = model.new_bool_var(f"tour_{k}_{m}")
                group.append(x)
                model.add_hint(x, int(m == 0))
                for j, (i, _, sec) in enumerate(opt[k]):
                    visits.setdefault(i, []).append(x)
                    benefit = rows[i]["score"] + urgent * bool(rows[i].get("help"))
                    value = (
                        benefit * scale
                        - sec
                        - penalty * int(i in old and old[i] != (k, j))
                    )
                    objective.append(x * value)
                    if m == 0:
                        fallback_value += value
                if opt[k]:
                    if m == 0:
                        fallback_value -= travel.back(
                            rows[opt[k][-1][0]]["node"], w.home
                        )
                    objective.append(
                        -x * travel.back(rows[opt[k][-1][0]]["node"], w.home)
                    )
            model.add_exactly_one(group)
            picks.append(group)
        for group in visits.values():
            model.add_at_most_one(group)
        # A time-limited feasible incumbent must never regress below greedy.
        model.add(sum(objective) >= fallback_value)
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
    current = {i: (k, j) for k, seq in enumerate(ids) for j, i in enumerate(seq)}
    missed = sorted(set(rows) - {i for seq in ids for i in seq})
    return {
        "routes": routes,
        "engine": status,
        "unassigned": missed,
        "reasons": {i: reason(travel, workers, rows[i]) for i in missed},
        "diff": [
            {"id": i, "before": old.get(i), "after": current.get(i)}
            for i in sorted(old.keys() | current.keys())
            if old.get(i) != current.get(i)
        ],
        "urgent_unassigned": [i for i in missed if rows[i].get("help")],
        "churn": changes(previous, ids),
        "elapsed": time.perf_counter() - start,
    }
