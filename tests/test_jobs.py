from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from backend import main
from backend.drill import seed, valid


def test_edge():
    s = seed()

    def action(role, name, **kw):
        main.act(s, role, name, main.Action(**kw))

    action("coordinator", "plan")
    action("coordinator", "approve", reviewed=True)
    leg = s["route"][0]
    target = leg["id"]
    finish = leg["finish"]
    action("volunteer", "start", target=target)
    action("volunteer", "move", target=target)
    assert (
        not s["approved"]
        and s["transit"][2] == 45
        and s["route"][0]["finish"] == finish
        and valid(s)
    )
    action("coordinator", "approve", reviewed=True)
    action("volunteer", "move", target=target)
    assert (
        s["position"] == s["route"][0]["path"][0] and not s.get("transit") and valid(s)
    )


@pytest.mark.parametrize("outcome", ["stale", "cancelled", "failed", "proposed"])
def test_jobs(tmp_path, monkeypatch, outcome):
    monkeypatch.setattr(main, "db", str(tmp_path / "jobs.db"))
    monkeypatch.setenv("LOCAL_DRILL", "1")
    client = TestClient(main.app)
    token = client.post(
        "/api/v1/local/coordinator", headers={"X-Drill": "synthetic"}
    ).json()["data"]
    key = "00a6d351-74e9-4431-879b-08db4d811c7d"
    headers = {
        "Authorization": "Bearer " + token,
        "Idempotency-Key": key,
        "If-Match": "1",
    }
    base = "/api/v1/jobs"
    url = base + "/" + key
    original = main.plan

    def race(state):
        if outcome == "failed":
            raise ValueError("test")
        if outcome == "cancelled":
            assert client.post(url + "/cancel", headers=headers).status_code == 200
        if outcome == "stale":
            with closing(main.connect()) as c, c:
                c.execute("UPDATE drill SET version=version+1")
        return original(state)

    monkeypatch.setattr(main, "plan", race)
    assert client.post(base, headers=headers).status_code == 202
    assert client.get(url, headers=headers).json()["data"]["status"] == outcome
    monkeypatch.setattr(main, "plan", original)
    if outcome == "failed":
        assert client.post(url + "/retry", headers=headers).status_code == 200
        assert client.get(url, headers=headers).json()["data"]["status"] == "proposed"
    main.run_job(key, 1)
    assert client.post(base, headers=headers).status_code == 202
    with closing(main.connect()) as c:
        version, approved = c.execute(
            "SELECT version,json_extract(body,'$.approved') FROM drill"
        ).fetchone()
        assert version == (1 if outcome == "cancelled" else 2) and not approved


def test_private_subject(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "db", str(tmp_path / "private.db"))
    monkeypatch.setenv("LOCAL_DRILL", "1")
    client = TestClient(main.app)

    def headers(role):
        token = client.post(
            "/api/v1/local/" + role, headers={"X-Drill": "synthetic"}
        ).json()["data"]
        return {
            "Authorization": "Bearer " + token,
            "If-Match": "1",
            "X-Confirm": "erase",
        }

    url = "/api/v1/subject"
    h = headers("household")
    assert client.get(url, headers=headers("coordinator")).status_code == 403
    assert "node" not in client.get(url, headers=h).text
    with closing(main.connect()) as c, c:
        c.execute("INSERT INTO subscriptions VALUES(1,0)")
        c.execute("INSERT INTO bindings VALUES('test','telegram','x',1,0,0)")
    assert client.delete(url, headers=h).status_code == 200
    assert client.delete(url, headers=h).status_code == 409
    with closing(main.connect()) as c:
        assert c.execute("SELECT count(*) FROM bindings").fetchone()[0] == 0
        assert c.execute("SELECT count(*) FROM subscriptions").fetchone()[0] == 0
        assert not c.execute(
            "SELECT json_extract(body,'$.rows[0].consent') FROM drill"
        ).fetchone()[0]


def test_mid_edge_closure():
    s = seed()
    s["rows"] = [dict(s["rows"][0], node=1, deadline=7200)]
    main.act(s, "coordinator", "plan", main.Action())
    main.act(s, "coordinator", "approve", main.Action(reviewed=True))
    main.act(s, "volunteer", "start", main.Action())
    main.act(s, "volunteer", "move", main.Action())
    main.act(s, "coordinator", "closure", main.Action())
    assert s["paused"] and not s["approved"] and not s["route"]
    main.act(s, "coordinator", "release", main.Action(reviewed=True, category="origin"))
    assert s["position"] == 0 and not s.get("transit") and valid(s)


def test_job_reasons(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "db", str(tmp_path / "constraints.db"))
    monkeypatch.setenv("LOCAL_DRILL", "1")
    c = TestClient(main.app)

    def auth(role):
        return {
            "Authorization": "Bearer "
            + c.post("/api/v1/local/" + role, headers={"X-Drill": "synthetic"}).json()[
                "data"
            ]
        }

    headers = {
        **auth("coordinator"),
        "If-Match": "1",
        "Idempotency-Key": "20a6d351-74e9-4431-879b-08db4d811c7d",
    }
    with closing(main.connect()) as db, db:
        db.execute("UPDATE drill SET body=json_set(body,'$.rows[0].deadline',1)")
    assert (
        c.post("/api/v1/jobs", headers={**headers, **auth("volunteer")}).status_code
        == 403
    )
    assert c.post("/api/v1/jobs", headers=headers).status_code == 202
    state = c.get("/api/v1/inbox", headers=headers).json()["data"]
    assert (
        not state["approved"]
        and state["summary"]["reasons"]["0"] == "deadline or opening window"
    )
    assert state["route"] and valid(state)
    assert not c.get("/api/v1/inbox", headers=auth("volunteer")).json()["data"]["route"]
