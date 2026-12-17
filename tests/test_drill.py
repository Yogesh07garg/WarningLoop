from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend import main
from backend.drill import plan, seed, valid


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "db", str(tmp_path / "test.db"))
    monkeypatch.setenv("LOCAL_DRILL", "1")
    return TestClient(main.app)


def login(c, role):
    token = c.post("/api/v1/local/" + role, headers={"X-Drill": "synthetic"}).json()[
        "data"
    ]
    return {"Authorization": "Bearer " + token}


def post(c, h, action, v, key=None, **kw):
    return c.post(
        "/api/v1/drills/current/" + action,
        json=kw,
        headers={**h, "If-Match": str(v), "Idempotency-Key": key or str(uuid4())},
    )


def test_receipt_replay_after_reset(client):
    household, coordinator = [
        login(client, role) for role in ("household", "coordinator")
    ]
    key = str(uuid4())
    first = post(client, household, "ack", 1, key)
    assert first.is_success
    assert post(client, coordinator, "reset", 2, reviewed=True).is_success
    assert post(client, household, "ack", 1, key).json() == first.json()
    assert post(client, household, "ack", 1).status_code == 409
    assert post(client, household, "ack", 3, target=1).status_code == 403
    inbox = client.get("/api/v1/inbox", headers=coordinator).json()
    assert inbox["version"] == 3 and not inbox["data"]["rows"][0]["ack"]


def test_flow(client):
    c = client
    h, o, w = [login(c, k) for k in ("household", "coordinator", "volunteer")]
    assert c.get("/api/v1/inbox").status_code == 401
    assert post(c, h, "ack", 1, target=1).status_code == 403
    assert post(c, h, "help", 1, category="Blankets").is_success
    key = str(uuid4())
    with ThreadPoolExecutor(20) as pool:
        results = list(pool.map(lambda _: post(c, h, "ack", 2, key).json(), range(20)))
    assert all(r == results[0] and r["version"] == 3 for r in results)
    assert post(c, h, "help", 2, key, category="Blankets").status_code == 409
    rows = c.get("/api/v1/inbox", headers=h).json()["data"]["rows"]
    assert len(rows) == 1 and rows[0]["ack"] and rows[0]["help"] == ["Blankets"]
    assert post(c, o, "plan", 3).is_success
    assert post(c, o, "approve", 4).status_code == 409
    assert post(c, o, "approve", 4, reviewed=True).is_success
    stops = c.get("/api/v1/inbox", headers=w).json()["data"]["route"]
    assert 0 in [stop["id"] for stop in stops]
    assert post(c, w, "Reached", 5, target=stops[1]["id"]).status_code == 403
    assert post(c, w, "Reached", 5, target=stops[0]["id"]).is_success
    assert post(c, o, "closure", 6).is_success
    assert post(c, o, "approve", 6, reviewed=True).status_code == 409
    assert c.get("/api/v1/inbox", headers=w).json()["data"]["rows"] == []


@pytest.mark.parametrize("number", [17, 42, 91])
def test_validate(number):
    s = seed(number)
    s["route"] = plan(s)
    assert valid(s)
    s["route"][0]["finish"] -= 1
    assert not valid(s)


def test_multi_worker_handoff(client):
    c = client
    o, w, b = [login(c, k) for k in ("coordinator", "volunteer", "backup")]
    assert c.get("/api/v1/inbox", headers=b).status_code == 403
    assert post(c, o, "backup", 1).is_success
    assert post(c, o, "plan", 2).is_success
    assert post(c, o, "approve", 3, reviewed=True).is_success

    def route(h):
        return c.get("/api/v1/inbox", headers=h).json()["data"]["route"]

    first, second = route(w), route(b)
    assert (
        first
        and second
        and not {x["id"] for x in first}.intersection(x["id"] for x in second)
    )
    assert post(c, b, "Reached", 4, target=first[0]["id"]).status_code == 403
    assert post(c, b, "Reached", 4, target=second[0]["id"]).is_success
    assert post(c, w, "availability", 5).is_success
    assert not route(b) and not route(w)
    proposal = route(o)
    assert proposal and all(x["worker"] == 1 for x in proposal)
    assert proposal[0]["path"][0] == second[0]["path"][-1]
    assert proposal[0]["finish"] > second[0]["finish"]
    assert post(c, o, "approve", 6, reviewed=True).is_success
    assert route(b) == proposal
