"""Local rehearsal only. Grid travel times are synthetic seconds."""

import itertools
import random

import networkx as nx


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


def plan(state):
    g = graph(state["closed"])
    node = state["position"]
    t = state["clock"]
    route = []
    if not state["available"]:
        return route
    pending = [r for r in state["rows"] if priority(r, t)]
    for r in sorted(pending, key=lambda r: (-r["score"], r["deadline"], r["id"])):
        if len(route) >= 8:
            break
        try:
            path = nx.shortest_path(g, node, r["node"], weight="seconds")
        except nx.NetworkXNoPath:
            continue
        finish = t + 90 * (len(path) - 1) + 180
        if (
            finish <= r["deadline"]
            and finish + nx.shortest_path_length(g, r["node"], 0, weight="seconds")
            <= 7200
        ):
            route.append({"id": r["id"], "path": path, "finish": finish})
            node, t = r["node"], finish
    return route


def valid(state):
    g = graph(state["closed"])
    seen = set()
    t = state["clock"]
    node = state["position"]
    for leg in state["route"]:
        r = state["rows"][leg["id"]]
        path = leg["path"]
        if (
            r["id"] in seen
            or not priority(r, t)
            or path[0] != node
            or path[-1] != r["node"]
            or not nx.is_path(g, path)
        ):
            return False
        seen.add(r["id"])
        t += 180 + sum(g[a][b]["seconds"] for a, b in itertools.pairwise(path))
        if t != leg["finish"] or t > r["deadline"]:
            return False
        node = r["node"]
    return (
        state["available"]
        and 0 < len(seen) <= 8
        and t + nx.shortest_path_length(g, node, 0, weight="seconds") <= 7200
    )
