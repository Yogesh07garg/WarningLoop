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
    assert post(c, w, "Reached", 5).is_success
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
