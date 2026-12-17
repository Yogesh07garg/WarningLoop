import json
import time
from contextlib import closing
from datetime import UTC, datetime
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from fastapi.testclient import TestClient

from backend import cloud, main
from backend.alerts import lifecycle
from backend.providers import Receipt, bind, redeem
from tests.test_drill import login, post
from tests.test_extended import fixture


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "db", str(tmp_path / "test.db"))
    monkeypatch.setenv("LOCAL_DRILL", "1")
    return TestClient(main.app)


@pytest.mark.parametrize("role", ["household", "volunteer"])
def test_restricted(app, role):
    h = login(app, role)
    for route in ("audit", "delivery", "benchmarks/roads01", "layers/river"):
        assert app.get("/api/v1/" + route, headers=h).status_code == 403
    for op in ("approve", "backup", "advance", "closure", "reset", "large"):
        assert post(app, h, op, 1, reviewed=True).status_code == 403
    assert app.post("/api/v1/logout", headers=h).is_success
    assert app.get("/api/v1/inbox", headers=h).status_code == 401


def test_consent_and_lifecycle(app):
    o, h = login(app, "coordinator"), login(app, "household")
    assert post(app, h, "help", 1, category="bogus").status_code == 422
    assert post(app, h, "ack", 1, role="coordinator").status_code == 422
    assert post(app, o, "reset", 1, reviewed="yes").status_code == 422
    assert post(app, h, "help", 1, category="Shelter information").is_success
    assert post(app, h, "ack", 2).is_success
    assert post(app, o, "fulfill", 3, category="Shelter information").status_code == 422
    assert post(
        app, o, "fulfill", 3, category="Shelter information", reviewed=True
    ).is_success
    row = app.get("/api/v1/inbox", headers=h).json()["data"]["rows"][0]
    assert (
        row["ack"] and not row["help"] and row["fulfilled"] == ["Shelter information"]
    )
    assert post(app, h, "help", 4, category="Shelter information").is_success
    assert app.get("/api/v1/inbox", headers=h).json()["data"]["rows"][0]["pending"]


def test_reply_epoch(app):
    o = login(app, "coordinator")
    with closing(main.connect()) as c, c:
        buttons = bind(c, "telegram", "17", 1, True)["reply_markup"]["inline_keyboard"]
        c.commit()
        assert post(app, o, "advance", 1).is_success

        def click(i):
            return redeem(c, Receipt("telegram", "17", buttons[i][0]["callback_data"]))

        assert click(1) == "recorded"
        assert click(0) == "recorded"
        v, body = c.execute("SELECT version,body FROM drill").fetchone()
        r = json.loads(body)["rows"][0]
        assert r["ack"] and r["help"] == ["Blankets"]
        c.commit()
        assert post(app, o, "reset", v, reviewed=True).is_success
        with pytest.raises(ValueError, match="Stale"):
            click(2)


def test_chains():
    b = fixture("b", "Update", 2, "test,a,2026-12-17T01:00:00Z")
    c = fixture("c", "Update", 3, "test,b,2026-12-17T02:00:00Z")
    now = datetime(2026, 12, 17, 4, tzinfo=UTC)
    assert lifecycle([c, b], now)[0]["state"] == "Unknown reference"
    assert lifecycle([c, b, fixture()], now)[0]["state"] == "Within validity"
    cancel = fixture("b", "Cancel", 2, "test,a,2026-12-17T01:00:00Z")
    assert lifecycle([c, cancel, fixture()], now)[0]["state"] == "Cancelled chain"


def test_oidc(monkeypatch):
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    monkeypatch.setattr(
        cloud,
        "verifier",
        lambda issuer: SimpleNamespace(
            get_signing_key_from_jwt=lambda token: SimpleNamespace(
                key=private.public_key()
            )
        ),
    )
    monkeypatch.setenv("CLIENT_ID", "fixture")
    monkeypatch.setenv("ISSUER", "https://example.invalid")
    monkeypatch.setenv("SUBJECTS", '{"test":"household"}')
    now = int(time.time())

    def token(**options):
        claims = {
            "exp": now + 60,
            "iat": now,
            "iss": "https://example.invalid",
            "sub": "test",
            "client_id": "fixture",
            "token_use": "access",
            **options,
        }
        return "Bearer " + jwt.encode(claims, private, algorithm="RS256")

    assert cloud.authenticate(token())[0] == "household"
    for value in (
        token(exp=now - 100),
        token(iss="fake"),
        token(client_id="fake"),
        token(token_use="id"),
        token(sub="other"),
        token(aud="other"),
        token() + "broken",
    ):
        with pytest.raises(HTTPException):
            cloud.authenticate(value)


def test_reopen_and_timing_tamper():
    from backend.drill import graph, plan, seed, valid

    state = seed()
    state["route"] = plan(state)
    assert valid(state)
    state["route"][0]["seconds"] += 1
    assert not valid(state)
    assert graph(False).has_edge(0, 1)
    main.act(state, "coordinator", "closure", main.Action())
    assert state["closed"] and not graph(state["closed"]).has_edge(0, 1)
    assert valid(state) and not state["approved"]
    main.act(state, "coordinator", "closure", main.Action())
    assert graph(state["closed"]).has_edge(0, 1) and valid(state)


def test_deadline_clears_approved_work(app):
    o = login(app, "coordinator")
    assert post(app, o, "plan", 1).is_success
    assert post(app, o, "approve", 2, reviewed=True).is_success
    for i in range(24):
        assert post(app, o, "advance", 3 + i).is_success
    state = app.get("/api/v1/inbox", headers=o).json()["data"]
    assert state["clock"] == 7200 and not state["route"] and not state["approved"]
    assert post(app, o, "approve", 27, reviewed=True).status_code == 409
