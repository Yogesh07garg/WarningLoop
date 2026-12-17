"""Seeded construction and mutation properties for the independent checker."""

import random
from copy import deepcopy

from backend.allocation import Worker, solve, validate
from backend.drill import graph
from backend.roads import Travel


def test_route_properties():
    for number in range(48):
        rng = random.Random(number)
        g = graph(number % 2)
        workers = [
            Worker(
                0,
                rng.randrange(300),
                0,
                capacity=rng.randint(1, 5),
                available=i == 0 or rng.choice([True, False]),
            )
            for i in range(2)
        ]
        rows = {
            i: {
                "node": rng.randrange(1, 100),
                "score": rng.randint(1, 100),
                "deadline": rng.randint(400, 7200),
                "safe": rng.random() > 0.15,
                "consent": rng.random() > 0.15,
                "active": rng.random() > 0.15,
            }
            for i in range(25)
        }
        rows[0].update(node=1, safe=True, consent=True, active=True, deadline=6000)
        result = solve(Travel(g), workers, rows, budget=0)
        routes = result["routes"]
        assert validate(g, workers, rows, routes), number
        assigned = [x["id"] for route in routes for x in route]
        assert assigned and len(assigned) == len(set(assigned)), number
        assert set(result["unassigned"]) == set(rows) - set(assigned)
        for i in assigned:
            assert all(rows[i][k] for k in ("active", "consent", "safe"))
        for k in ("active", "consent", "safe"):
            changed = deepcopy(rows)
            changed[assigned[0]][k] = False
            assert not validate(g, workers, changed, routes), number
        broken = deepcopy(routes)
        next(r for r in broken if r)[0]["finish"] += 1
        assert not validate(g, workers, rows, broken), number
