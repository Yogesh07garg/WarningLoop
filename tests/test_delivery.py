import json
import subprocess
import sys
import time
from contextlib import closing

import httpx
import pytest

from backend import main
from backend.delivery import Destination, deliver_once, enqueue, recover


def destination():
    return Destination("telegram", "123", "123:test", int(time.time()) + 600)


def test_dead_worker(tmp_path, monkeypatch):
    path = str(tmp_path / "worker.db")
    monkeypatch.setattr(main, "db", path)
    d = destination()
    with closing(main.connect()) as c:
        key = enqueue(c, d, 1, approved=True)
        assert key == enqueue(c, d, 1, approved=True)
        # Child exits after durable claim, before any network operation.
        code = """import os,sys,time
from backend import main,delivery
main.db=sys.argv[1]
dest=delivery.Destination('telegram','123','123:test',int(time.time())+600)
assert delivery.claim(main.connect(),sys.argv[2],dest)
os._exit(27)"""
        child = subprocess.run(
            [sys.executable, "-c", code, path, key],
            capture_output=True,
            timeout=30,
            check=False,
        )
        assert child.returncode == 27
        assert recover(c, time.time() + 121) == 1
        assert recover(c, time.time() + 122) == 0
        assert c.execute("SELECT state FROM outbox").fetchone()[0] == "UNKNOWN"
        assert (
            deliver_once(
                c,
                key,
                d,
                authorized=True,
                transport=httpx.MockTransport(lambda _: pytest.fail("unsafe retry")),
            )
            == "NOT_CLAIMED"
        )


def test_acceptance_is_not_receipt(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "db", str(tmp_path / "provider.db"))
    d = destination()

    def fixture(req):
        assert "DRILL ONLY" in json.loads(req.content)["text"]
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 17}})

    with closing(main.connect()) as c:
        with pytest.raises(ValueError):
            enqueue(c, d, 1)
        key = enqueue(c, d, 1, approved=True)
        with pytest.raises(ValueError):
            deliver_once(c, key, d)
        assert (
            deliver_once(
                c, key, d, authorized=True, transport=httpx.MockTransport(fixture)
            )
            == "SENT_TO_PROVIDER"
        )
        assert not json.loads(c.execute("SELECT body FROM drill").fetchone()[0])[
            "rows"
        ][0]["ack"]


def test_signed_status_cannot_acknowledge(tmp_path, monkeypatch):
    import hmac

    from fastapi.testclient import TestClient

    monkeypatch.setattr(main, "db", str(tmp_path / "status.db"))
    monkeypatch.setenv("WHATSAPP_APP_SECRET", "fixture")
    d = Destination(
        "whatsapp",
        "123",
        "test",
        int(time.time()) + 600,
        "555",
        "v1.0",
        int(time.time()) + 600,
    )
    with closing(main.connect()) as c:
        key = enqueue(c, d, 1, approved=True)
        transport = httpx.MockTransport(
            lambda _: httpx.Response(200, json={"messages": [{"id": "test-message"}]})
        )
        assert (
            deliver_once(c, key, d, authorized=True, transport=transport)
            == "SENT_TO_PROVIDER"
        )
        client = TestClient(main.app)
        for event, expected in [
            ("delivered", "DELIVERED"),
            ("sent", "duplicate"),
            ("read", "duplicate"),
        ]:
            value = {
                "statuses": [
                    {"id": "test-message", "recipient_id": "123", "status": event}
                ]
            }
            raw = json.dumps({"entry": [{"changes": [{"value": value}]}]}).encode()
            headers = {
                "x-hub-signature-256": "sha256="
                + hmac.digest(b"fixture", raw, "sha256").hex()
            }
            assert (
                client.post(
                    "/api/v1/webhooks/whatsapp", content=raw, headers=headers
                ).json()["outcome"]
                == expected
            )
        assert not json.loads(c.execute("SELECT body FROM drill").fetchone()[0])[
            "rows"
        ][0]["ack"]


@pytest.mark.parametrize(
    ("failure", "expected"), [(httpx.ConnectTimeout, 3), (httpx.ReadTimeout, 1)]
)
def test_retry_bound(tmp_path, monkeypatch, failure, expected):
    monkeypatch.setattr(main, "db", str(tmp_path / "retry.db"))
    attempts = []

    def fail(request):
        attempts.append(request.method)
        raise failure("fixture")

    with closing(main.connect()) as c:
        d = destination()
        key = enqueue(c, d, 1, approved=True)
        assert (
            deliver_once(
                c, key, d, authorized=True, transport=httpx.MockTransport(fail)
            )
            == "UNKNOWN"
        )
        assert len(attempts) == expected


def test_status_during_send(tmp_path, monkeypatch):
    import hmac

    from fastapi.testclient import TestClient

    monkeypatch.setattr(main, "db", str(tmp_path / "race.db"))
    monkeypatch.setenv("WHATSAPP_APP_SECRET", "fixture")
    until = int(time.time()) + 600
    dest = Destination("whatsapp", "123", "test", until, "555", "v1.0", until)

    def early(request):
        statuses = [
            {"recipient_id": r, "id": "mid", "status": s}
            for r, s in [
                ("999", "read"),
                ("123", "delivered"),
                ("123", "sent"),
                ("123", "delivered"),
            ]
        ]
        raw = json.dumps(
            {
                "entry": [
                    {"changes": [{"value": {"statuses": group}}]}
                    for group in [statuses[:2], statuses[2:]]
                ]
            }
        ).encode()
        headers = {
            "x-hub-signature-256": "sha256="
            + hmac.digest(b"fixture", raw, "sha256").hex()
        }
        response = TestClient(main.app).post(
            "/api/v1/webhooks/whatsapp", content=raw, headers=headers
        )
        assert response.json() == {
            "outcomes": ["rejected", "pending", "pending", "pending"]
        }
        return httpx.Response(200, json={"messages": [{"id": "mid"}]})

    with closing(main.connect()) as c:
        key = enqueue(c, dest, 1, approved=True)
        assert (
            deliver_once(
                c, key, dest, authorized=True, transport=httpx.MockTransport(early)
            )
            == "SENT_TO_PROVIDER"
        )
        assert c.execute("SELECT state FROM outbox").fetchone() == ("DELIVERED",)
        assert not c.execute("SELECT * FROM pending_status").fetchall()
        assert not json.loads(c.execute("SELECT body FROM drill").fetchone()[0])[
            "rows"
        ][0]["ack"]
