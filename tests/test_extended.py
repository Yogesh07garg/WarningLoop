from datetime import UTC, datetime

import pytest

from backend.alerts import lifecycle, parse, targets
from backend.allocation import Worker, solve, validate
from backend.drill import graph, plan, seed, valid
from backend.main import Action, act
from backend.roads import Travel


def fixture(name="a", kind="Alert", hour=1, ref=""):
    return parse(
        f"""<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><identifier>{name}</identifier><sender>test</sender><sent>2026-12-17T0{hour}:00:00Z</sent><status>Actual</status><msgType>{kind}</msgType><scope>Public</scope><references>{ref}</references><info><event>Cold Wave</event><severity>Severe</severity><expires>2026-12-17T08:00:00Z</expires><area><areaDesc>Fixture</areaDesc><polygon>1,1 2,1 2,2 1,1</polygon></area></info></alert>""".encode(),
        "fixture",
    )


def test_history():
    a = fixture()
    b = fixture("b", "Update", 2, "test,a,2026-12-17T01:00:00Z")
    c = fixture("c", "Cancel", 3, "test,b,2026-12-17T02:00:00Z")
    now = datetime(2026, 12, 17, 4, tzinfo=UTC)
    assert [r["state"] for r in lifecycle([c, a, b, a], now)] == [
        "Cancellation",
        "Superseded",
        "Superseded",
    ]
    assert lifecycle([b], now)[0]["state"] == "Unknown reference"
    assert lifecycle([a], now.replace(hour=8))[0]["state"].startswith("Expired")
    info = a["info"][0]
    assert (
        info["severity"] == "Severe"
        and targets(info, (1, 1))
        and not targets(info, (3, 3))
    )
    with pytest.raises(ValueError):
        parse(b"<html/>", "fixture")


def test_fallback():
    g = graph(False)
    rows = {i: {"node": 1, "score": 10, "deadline": 500} for i in range(5)}
    rows[1]["safe"] = False
    rows[2]["skill"] = "unavailable"
    rows[3]["consent"] = False
    rows[4]["node"] = 999
    workers = [Worker(0, 0, 0)]
    result = solve(Travel(g), workers, rows, budget=0)
    assert result["engine"] == "validated greedy fallback" and result["unassigned"] == [
        1,
        2,
        3,
        4,
    ]
    assert validate(g, workers, rows, result["routes"])
    assert not validate(g, [Worker(0, 0, 0, end=300)], rows, result["routes"])


def test_freeze():
    s = seed()
    s["route"] = plan(s)
    act(s, "coordinator", "approve", Action(reviewed=True))
    first = s["route"][0]["id"]
    act(s, "volunteer", "start", Action(target=first))
    act(s, "household", "help", Action(category="Blankets"))
    assert not s["approved"] and s["route"][0]["id"] == first and valid(s)
    act(s, "volunteer", "availability", Action())
    assert s["paused"] and not s["route"]
    act(s, "coordinator", "release", Action(reviewed=True))
    assert not s["paused"] and not s["route"]


def test_priority_unknowns():
    from backend.drill import priority

    row = seed()["rows"][0]
    row.update(factors={"Limited heating": None, "Base": 9000}, deadline=3600)
    assert priority(row, 0)
    assert row["score"] == 10 and sum("unknown" in r for r in row["reasons"]) == 2
    row.update(ack=True, help=["Blankets"])
    assert priority(row, 1800) and row["score"] == 130


def test_revision_permutations():
    from itertools import permutations

    a = fixture()
    b = fixture("b", "Update", 2, "test,a,2026-12-17T01:00:00Z")
    c = fixture("c", "Cancel", 3, "test,b,2026-12-17T02:00:00Z")
    now = datetime(2026, 12, 17, 4, tzinfo=UTC)
    for sequence in permutations([a, b, c, a]):
        assert not any(
            r["state"] == "Within validity" for r in lifecycle(sequence, now)
        )
    for sequence in permutations([b, c]):
        assert not any(
            r["state"] == "Within validity" for r in lifecycle(sequence, now)
        )
