import json
import time
from contextlib import closing
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from backend import alerts, main
from tests.test_drill import login
from tests.test_extended import fixture


def test_opt_in_lifecycle(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "db", str(tmp_path / "notices.db"))
    monkeypatch.setenv("LOCAL_DRILL", "1")
    client = TestClient(main.app)
    h, o, w = [login(client, r) for r in ("household", "coordinator", "volunteer")]
    with closing(main.connect()) as c, c:
        state = json.loads(c.execute("SELECT body FROM drill").fetchone()[0])
        state["rows"][0]["point"] = [1, 1]
        c.execute("UPDATE drill SET body=?", (json.dumps(state),))
    now = datetime.now(UTC)
    a = fixture()
    a["sent"] = (now - timedelta(hours=1)).isoformat()
    a["key"][2] = a["sent"]
    a["info"][0]["expires"] = (now + timedelta(hours=2)).isoformat()
    records = [a]
    monkeypatch.setattr(
        alerts,
        "refresh",
        lambda: {
            "attempt": time.time(),
            "stale": False,
            "history": alerts.lifecycle(records, now),
        },
    )
    path = "/api/v1/notifications"

    def check():
        assert client.post("/api/v1/alerts/import", headers=o).is_success

    def change(actor, action, item=a):
        return client.post(
            path,
            headers={**actor, "If-Match": "1"},
            json={"action": action, "reviewed": True, "digest": item["digest"]},
        )

    def history():
        return client.get(path, headers=h).json()["data"]["records"]

    check()
    assert client.get(path, headers=w).status_code == 403
    assert change(h, "activate").status_code == 403
    assert change(o, "activate").json()["data"]["changed"] == 0
    assert change(h, "subscribe").is_success
    assert change(o, "activate").json()["data"]["changed"] == 1
    assert change(o, "activate").json()["data"]["changed"] == 0
    assert history()[0]["status"] == "Active"
    b = fixture("b")
    b.update(
        sent=(now - timedelta(minutes=5)).isoformat(), msgType="Update", refs=[a["key"]]
    )
    b["key"][2] = b["sent"]
    b["info"][0]["expires"] = a["info"][0]["expires"]
    records.append(b)
    check()
    assert history()[0]["status"] == "Superseded"
    assert change(o, "activate").status_code == 409
    assert change(o, "activate", b).is_success
    cancel = fixture("c")
    cancel.update(
        sent=(now - timedelta(minutes=1)).isoformat(),
        msgType="Cancel",
        refs=[b["key"]],
        info=[],
    )
    records.append(cancel)
    check()
    assert [x["status"] for x in history()] == ["Cancelled", "Superseded"]
    d = fixture("d")
    d.update(sent=a["sent"])
    d["info"][0]["expires"] = a["info"][0]["expires"]
    records.append(d)
    check()
    assert change(o, "activate", d).json()["data"]["changed"] == 1
    with closing(main.connect()) as c, c:
        c.execute(
            "UPDATE notices SET expires=unixepoch()-1 WHERE digest=?", (d["digest"],)
        )
    assert history()[0]["status"] == "Expired"
    assert change(h, "withdraw").is_success
    assert history() == []


def test_code_requires_matching_namespace():
    info = {
        "areas": [{"geocodes": [["fixture", "001"]], "polygons": [], "circles": []}]
    }
    assert not alerts.targets(info, None, {("other", "001")})
    assert alerts.targets(info, None, {("fixture", "001")})
