"""Drill planning over a synthetic grid or a verified OSM extract."""

import random
from itertools import pairwise

import networkx as nx

from .allocation import Worker, solve, validate
from .roads import Travel, block, delhi, metres


def seed(number: int = 17, count: int = 100):
    rng = random.Random(number)
    rows = []
    for i in range(count):
        factors = {
            "Limited heating": 20 if rng.random() < 0.3 else 0,
            "Limited mobility": 40 if rng.random() < 0.2 else 0,
        }
        rows.append(
            {
                "id": i,
                "node": rng.randrange(1, 100),
                "ack": i > 0 and rng.random() < 0.6,
                "help": [],
                "fulfilled": [],
                "contact": "Pending",
                "factors": factors,
                "deadline": rng.choice([1800, 3600, 7200]),
            }
        )
    return {
        "rows": rows,
        "closed": False,
        "clock": 0,
        "route": [],
        "approved": False,
        "available": True,
        "position": 0,
        "seed": number,
    }


POLICY = "winter-v1"
WEIGHTS = {"Limited heating": 20, "Limited mobility": 40}


def priority(row, clock):
    factors = row.get("factors") or {}
    unknown = [k for k, weight in WEIGHTS.items() if factors.get(k) not in (0, weight)]
    reasons = {
        "Base": 10,
        **{k: factors[k] for k in WEIGHTS if k not in unknown},
        "Open request": 100 if row["help"] else 0,
        "Due within 30 min": 20 if row["deadline"] - clock <= 1800 else 0,
    }
    row.update(
        score=sum(reasons.values()),
        reasons=[
            POLICY,
            *[f"{k} +{v}" for k, v in reasons.items() if v],
            *[f"{k} unknown (0 points, review)" for k in unknown],
        ],
    )
    if not row.get("consent", True):
        return False
    return (not row["ack"] and row["contact"] != "Reached") or bool(row["help"])


def graph(closed):
    g = nx.DiGraph()
    for n in range(100):
        for m in [n + 1, n + 10]:
            if (
                m < 100
                and (m == n + 10 or n % 10 != 9)
                and not (closed and n == 0 and m == 1)
            ):
                g.add_edge(n, m, seconds=90)
                if n != 2:
                    g.add_edge(m, n, seconds=90)
    return g


class RoadPlacementError(ValueError):
    pass


def snap_stop(g, nodes, point, limit_m=100):
    """Find the nearest eligible node. Never invent a connecting road."""
    if not nodes:
        raise RoadPlacementError("No connected road")
    distance, node = min((metres(point, g.nodes[n]["point"]), n) for n in nodes)
    if not 0 <= distance <= limit_m:
        raise RoadPlacementError("No connected road within range")
    return node


def road_seed(number, count=100):
    s = seed(number, count)
    g = delhi()
    nodes = sorted(max(nx.strongly_connected_components(g), key=len, default=set()))
    if len(nodes) <= count:
        raise RoadPlacementError("Too few connected road points")
    home, *destinations = random.Random(number).sample(nodes, count + 1)
    for row, node in zip(s["rows"], destinations, strict=True):
        # Round the synthetic location, then verify its designated road access point.
        point = g.nodes[node]["point"]
        location = tuple(round(value, 5) for value in point)
        row.update(node=snap_stop(g, [node], location), point=point)
    s.update(roads=True, position=home, home=home, segment=[home, next(iter(g[home]))])
    return s


def snapshot(s, planning=False):
    g = (
        block(
            delhi(),
            s["segment"] if s["closed"] or (planning and s.get("window")) else None,
        )
        if s.get("roads")
        else graph(s["closed"])
    )
    pending = {r["id"]: r for r in s["rows"] if priority(r, s["clock"])}
    workers = []
    for k, member in enumerate(team(s)):
        if member.get("transit"):
            # A virtual source has only the unfinished forward arc. No reverse shortcut.
            a, b, spent = member["transit"]
            if g.has_edge(a, b):
                g = nx.DiGraph(g)
                edge = g[a][b]
                remaining = edge["seconds"] - spent
                attrs = {}
                if s.get("roads"):
                    ratio = spent / edge["seconds"]
                    attrs["point"] = [
                        x + (y - x) * ratio
                        for x, y in zip(
                            g.nodes[a]["point"], g.nodes[b]["point"], strict=True
                        )
                    ]
                g.add_node(-1 - k, **attrs)
                g.add_edge(
                    -1 - k,
                    b,
                    seconds=remaining,
                    meters=edge.get("meters", 0) * remaining / edge["seconds"],
                )
        started = member.get("started")
        workers.append(
            Worker(
                member["position"],
                max(s["clock"], member.get("elapsed", 0)),
                s.get("home", 0),
                capacity=8 - member.get("completed", 0),
                available=member["available"],
                frozen=(started,) if started in pending else (),
            )
        )
    return g, workers, pending


def team(s):
    return [s, s["backup"]] if "backup" in s else [s]


def assigned(s, index):
    return [leg for leg in s["route"] if leg.get("worker", 0) == index]


def plan(state):
    g, workers, rows = snapshot(state, planning=True)
    previous = []
    for k, member in enumerate(team(state)):
        route = assigned(state, k)
        previous.append([x["id"] for x in route])
        started = member.get("started")
        if started is not None and (
            not member["available"]
            or started not in rows
            or not route
            or route[0]["id"] != started
            or member["position"] not in g
            or not nx.is_path(g, route[0]["path"])
        ):
            state.update(paused=True, summary=None)
            return []
    try:
        result = solve(Travel(g), workers, rows, previous, budget=0.25)
    except ValueError as exc:
        if str(exc) != "Commitment requires review":
            raise
        state.update(paused=True, summary=None)
        return []
    route = []
    for k, legs in enumerate(result.pop("routes")):
        for leg in legs:
            leg["worker"] = k
            if state.get("roads"):
                leg["geometry"] = [g.nodes[n]["point"] for n in leg["path"]]
                leg["meters"] = round(
                    sum(g[u][v]["meters"] for u, v in pairwise(leg["path"]))
                )
            route.append(leg)
    state.update(summary=result, paused=False)
    return route


def valid(state):
    if not state["route"] or state.get("paused"):
        return False
    routes = [assigned(state, k) for k in range(len(team(state)))]
    if sum(map(len, routes)) != len(state["route"]):
        return False
    graph, workers, rows = snapshot(state, planning=True)
    return validate(graph, workers, rows, routes)
