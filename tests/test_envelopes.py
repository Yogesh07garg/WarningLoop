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
