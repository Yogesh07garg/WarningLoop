import json

import pytest

from backend import cloud


def test_queue_shapes():
    image = cloud.key("OP#test")
    event = {"dynamodb": {"NewImage": image, "Keys": image}}
    for body in [event, [event]]:
        assert cloud.queue_image({"body": json.dumps(body)}) == image
    for body in [[], [event, event], {"dynamodb": {"Keys": {}, "NewImage": image}}]:
        record = {"body": json.dumps(body), "messageId": "bad"}
        for worker in (cloud.consume, cloud.batch):
            assert worker([record], None, None) == {
                "batchItemFailures": [{"itemIdentifier": "bad"}]
            }


@pytest.mark.parametrize("age,stale", [(599, False), (601, True)])
def test_cooldown_freshness(monkeypatch, age, stale):
    import zlib

    now = cloud.time.time()
    source = {"attempt": now, "checked": now - age, "stale": False}
    row = {
        "expires": cloud.number(int(now + 900)),
        "payload": {"B": zlib.compress(json.dumps({"source": source}).encode())},
    }
    monkeypatch.setattr(cloud, "read", lambda *args: row)
    assert cloud.source_tick(None, None) == {"source": "cooldown", "stale": stale}


def test_erased_response_replay(monkeypatch):
    import uuid

    from fastapi import HTTPException

    pointer = {"version": cloud.number(3), "epoch": cloud.number(3)}
    monkeypatch.setattr(
        cloud,
        "read",
        lambda db, table, key: (
            pointer if key == "STATE" else {"expires": cloud.number(9999999999)}
        ),
    )
    monkeypatch.setattr(cloud, "admit", lambda *args: None)
    monkeypatch.setattr(cloud, "restore", lambda *args: {})
    monkeypatch.setattr(cloud, "authenticate", lambda _: ("household", "fixture"))
    request = {
        "rawPath": "/api/v1/drills/current/ack",
        "requestContext": {"http": {"method": "POST"}},
        "body": "{}",
        "headers": {"if-match": "1", "idempotency-key": str(uuid.uuid4())},
    }
    with pytest.raises(HTTPException) as error:
        cloud.dispatch(request, None, None)
    assert error.value.status_code == 409 and "erased" in error.value.detail
