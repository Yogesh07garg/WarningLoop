"""Local rehearsal only. Grid travel times are synthetic seconds."""

import random

import networkx as nx

from .allocation import Worker, solve, validate
from .roads import Travel, block, delhi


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


def priority(row, clock):
    reasons = {
        "Base": 10,
        **row["factors"],
        "Open request": 100 if row["help"] else 0,
        "Due within 30 min": 20 if row["deadline"] - clock <= 1800 else 0,
    }
    row.update(
        score=sum(reasons.values()),
        reasons=[f"{k} +{v}" for k, v in reasons.items() if v],
    )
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


def road_seed(number):
    s = seed(number)
    g = delhi()
    nodes = sorted(max(nx.strongly_connected_components(g), key=len))
    home, *destinations = random.Random(number).sample(nodes, 101)
    for row, node in zip(s["rows"], destinations, strict=True):
        row.update(node=node, point=g.nodes[node]["point"])
    s.update(roads=True, position=home, home=home, segment=[home, next(iter(g[home]))])
    return s


def snapshot(s):
    g = (
        block(delhi(), s["segment"] if s["closed"] else None)
        if s.get("roads")
        else graph(s["closed"])
    )
    pending = {r["id"]: r for r in s["rows"] if priority(r, s["clock"])}
    started = s.get("started")
    frozen = (started,) if started in pending else ()
    worker = Worker(
        s["position"],
        s["clock"],
        s.get("home", 0),
        capacity=8 - s.get("completed", 0),
        available=s["available"],
        frozen=frozen,
    )
    return g, [worker], pending


def plan(state):
    g, workers, rows = snapshot(state)
    previous = [[x["id"] for x in state["route"]]]
    started = state.get("started")
    if started is not None and (
        not state["available"]
        or started not in rows
        or not state["route"]
        or not nx.is_path(g, state["route"][0]["path"])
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
    route = result.pop("routes")[0]
    if state.get("roads"):
        for leg in route:
            leg["geometry"] = [g.nodes[n]["point"] for n in leg["path"]]
            leg["meters"] = round(
                sum(
                    g[u][v]["meters"]
                    for u, v in zip(leg["path"], leg["path"][1:], strict=False)
                )
            )
    state.update(summary=result, paused=False)
    return route


def valid(state):
    return (
        bool(state["route"])
        and not state.get("paused")
        and validate(*snapshot(state), [state["route"]])
    )
