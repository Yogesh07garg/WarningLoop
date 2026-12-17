"""Synthetic CAP only, including code-only administrative districts."""

import json
from contextlib import closing
from datetime import UTC, datetime, timedelta
from itertools import permutations

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import alerts, main
from tests.test_drill import login


def document(n, kind="Alert", parent=None):
    def stamp(offset):
        return (BASE_TIME + timedelta(minutes=offset)).isoformat()

    ref = ""
    if parent is not None:
        ref = f"district,{parent:08},{stamp(parent)}"
    return f"""<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
    <identifier>{n:08}</identifier><sender>district</sender><sent>{stamp(n)}</sent>
    <status>Actual</status><msgType>{kind}</msgType><scope>Public</scope>
    <references>{ref}</references><info><event>Exercise</event>
    <urgency>Expected</urgency><severity>Severe</severity><certainty>Likely</certainty>
    <expires>{stamp(240)}</expires><area><areaDesc>Fixture</areaDesc>
    <geocode><valueName>district</valueName><value>001</value></geocode>
    <geocode><valueName>other</valueName><value>002</value></geocode>
    <circle>1,1 0</circle><polygon>2,2 2,3 3,3 3,2 2,2</polygon>
    </area></info></alert>""".encode()


BASE_TIME = datetime.now(UTC).replace(microsecond=0) - timedelta(hours=1)


def test_boundary_and_revision_order():
    a, b, c, d = [
        alerts.parse(x, "fixture")
        for x in (
            document(1),
            document(2, "Update", 1),
            document(3, "Update", 1),
            document(4, "Cancel", 2),
        )
    ]
    v = a["info"][0]
    assert alerts.targets(v, (1, 1)) and alerts.targets(v, (2, 2.5))
    assert not alerts.targets(v, (1.99999, 2.5), {("ward", "001")})
    assert alerts.targets(v, None, {("district", "001")})
    for order in permutations([a, b, c, d, a]):
        assert all(
            i["state"] != "Within validity"
            for i in alerts.lifecycle(order, datetime.now(UTC))
        )
    assert (
        alerts.lifecycle([a, d], datetime.now(UTC))[0]["state"]
        == "Revision under review"
    )
    for invalid in [
        b"<alert>",
        b"<!DOCTYPE alert><alert/>",
        document(1).replace(b"+00:00", b""),
    ]:
        with pytest.raises(ValueError):
            alerts.parse(invalid, "fixture")


def test_replay_through_api(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "db", str(tmp_path / "test.db"))
    monkeypatch.setenv("LOCAL_DRILL", "1")
    client = TestClient(main.app)
    h, o = [login(client, r) for r in ("household", "coordinator")]
    with closing(main.connect()) as c, c:
        body = json.loads(c.execute("SELECT body FROM drill").fetchone()[0])
        body["rows"][0].update(point=[9, 9], verified_codes=[["district", "001"]])
        c.execute("UPDATE drill SET body=?", (json.dumps(body),))
    source = {1: document(1), 2: document(2, "Update", 1), 3: document(3, "Cancel", 2)}
    store = {"cache": {}, "history": []}
    path = "/api/v1/notifications"
    requested = []

    def respond(request):
        if str(request.url) == alerts.FEED:
            return httpx.Response(200, text=alerts.CAP + f"{sample:08}")
        number = int(str(request.url).split("=")[-1])
        requested.append(number)
        return httpx.Response(200, content=source[number])

    def refresh():
        store["attempt"] = 0
        return alerts.refresh_snapshot(store, transport=httpx.MockTransport(respond))

    monkeypatch.setattr(alerts, "refresh", refresh)

    def preview():
        response = client.post("/api/v1/alerts/import", headers=o)
        assert response.is_success
        return response.json()["data"]

    def send(action, digest):
        return client.post(
            path,
            headers={**(o if action == "activate" else h), "If-Match": "1"},
            json={"reviewed": True, "action": action, "digest": digest},
        )

    sample = 2
    data = preview()
    assert requested == [2, 1]
    info = data["history"][0]["info"][0]
    assert info["matched"] == 1 and info["unresolved_codes"] == [["other", "002"]]
    digest = data["verified"]
    assert send("subscribe", digest).is_success
    assert send("activate", digest).json()["data"]["changed"] == 1
    assert send("activate", digest).json()["data"]["changed"] == 0
    sample = 3
    preview()
    for sample in range(4, 31):
        source[sample] = document(sample)
        refresh()
    store = json.loads(json.dumps(store))
    sample = 2
    preview()
    assert send("activate", digest).status_code == 409
    records = TestClient(main.app).get(path, headers=h).json()["data"]["records"]
    assert [r["status"] for r in records] == ["Cancelled"]
