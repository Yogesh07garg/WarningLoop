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
            "verified": records[-1]["digest"],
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


def test_conditional_sampling_and_outage(monkeypatch):
    import httpx

    store = {"cache": {}, "history": []}
    calls = []
    offline = False

    def respond(request):
        calls.append(str(request.url))
        if len(calls) == 1:
            return httpx.Response(503)
        if offline:
            return httpx.Response(429, headers={"Retry-After": "600"})
        if str(request.url) == alerts.FEED:
            if len(calls) > 2:
                assert request.headers["If-None-Match"] == "fixture"
                return httpx.Response(304)
            return httpx.Response(
                200,
                text=alerts.CAP + "12345678 " + alerts.CAP + "98765432",
                headers={"ETag": "fixture"},
            )
        identifier = str(request.url).split("=")[-1]
        xml = f"""<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><identifier>{identifier}</identifier><sender>fixture</sender><sent>2026-12-17T01:00:00Z</sent><status>Actual</status><msgType>Alert</msgType><scope>Public</scope><info><event>Fixture only</event><severity>Severe</severity><expires>2026-12-17T08:00:00Z</expires></info></alert>"""
        return httpx.Response(200, text=xml)

    def refresh():
        store["attempt"] = 0
        return alerts.refresh_snapshot(store, transport=httpx.MockTransport(respond))

    first = refresh()
    assert first["responses"] == [200, 200] and len(calls) == 3
    second = refresh()
    assert second["responses"] == [304, 200]
    assert [r["verified_sample"] for r in alerts.activation_records(second)] == [
        False,
        True,
    ]
    offline = True
    failed = refresh()
    assert len(calls) == 6 and failed["stale"] and not alerts.activation_records(failed)
    assert refresh()["stale"] and len(calls) == 6
    start = alerts.time.time()
    for i in range(1, 13):
        monkeypatch.setattr(alerts.time, "time", lambda i=i: start + 601 * i)
        assert refresh()["stale"] and len(calls) == 6 + i
    monkeypatch.setattr(alerts.time, "time", lambda: start + 601 * 13)
    offline = False
    recovered = refresh()
    assert not recovered["stale"] and recovered["verified"] == first["verified"]
