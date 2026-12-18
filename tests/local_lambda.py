"""Local-only Lambda exercise. Never include this adapter in a deployment."""

import json
import time
import uuid
from unittest.mock import patch

import boto3

from backend import cloud
from backend.drill import valid


def handler(event, context):
    db = boto3.client(
        "dynamodb",
        endpoint_url="http://wl-db:8000",
        region_name="ap-south-1",
        aws_access_key_id="local",
        aws_secret_access_key="local",
    )
    table = "trial42"
    if "rawPath" in event:
        return browser(event, db, table, context)
    if event == {"verify": True}:
        pointer = cloud.read(db, table, "STATE")
        assert pointer["version"] == cloud.number(8)
        restored = cloud.restore(db, table, pointer)
        assert valid(restored) and restored["closed"] and not restored["approved"]
        assert restored["rows"][0]["ack"] and restored["rows"][0]["help"] == [
            "Blankets"
        ]
        return {"mode": "RESTORED", "revision": 8}
    if event == {"initialize": True} and table in db.list_tables()["TableNames"]:
        return {"ready": True}
    db.create_table(
        TableName=table,
        BillingMode="PAY_PER_REQUEST",
        KeySchema=[
            {"AttributeName": "pk", "KeyType": "HASH"},
            {"AttributeName": "sk", "KeyType": "RANGE"},
        ],
        AttributeDefinitions=[
            {"AttributeName": k, "AttributeType": "S"} for k in ("pk", "sk")
        ],
    )
    if event == {"initialize": True}:
        return {"ready": True}
    trace = []

    def snapshot():
        return cloud.restore(db, table, cloud.read(db, table, "STATE"))

    def post(action, revision, **payload):
        role = "household" if action in ("ack", "help") else "coordinator"
        path = "jobs" if action == "jobs" else "drills/current/" + action
        request = {
            "rawPath": "/api/v1/" + path,
            "requestContext": {"http": {"method": "POST"}},
            "headers": {
                "authorization": "Bearer fixture",
                "if-match": str(revision),
                "idempotency-key": str(uuid.uuid4()),
            },
            "body": json.dumps(payload),
        }
        with patch.object(cloud, "authenticate", return_value=(role, role)):
            result = cloud.dispatch(request, db, table)
            assert cloud.dispatch(request, db, table) == result
        trace.append(action)
        return result["data"]

    def publish(identifier, revision):
        row = cloud.current_job(db, table, identifier)
        start = time.monotonic()
        if revision == 5:
            row.update(
                attempt=cloud.number(1), lease=cloud.number(int(time.time()) + 100)
            )
            running = cloud.transition(db, table, row, "running")
            assert not cloud.execute(db, table, identifier)
            running["lease"] = cloud.number(0)
            assert cloud.transition(db, table, running, "running")
            trace.append("expired lease")
        message = {
            "messageId": "fixture",
            "body": json.dumps(
                [{"dynamodb": {"Keys": cloud.key(row["sk"]["S"]), "NewImage": row}}]
            ),
        }
        assert not cloud.consume([message, message], db, table)["batchItemFailures"]
        assert cloud.current_job(db, table, identifier)["phase"]["S"] == "succeeded"
        assert cloud.read(db, table, "STATE")["version"] == cloud.number(revision)
        state = snapshot()
        assert state["route"] and valid(state) and not state["approved"]
        trace.append(
            {
                "validatedRevision": revision,
                "primaryStops": len(state["route"]),
                "seconds": round(time.monotonic() - start, 3),
            }
        )
        return state

    post("reset", 1, reviewed=True, category="Cold wave")
    assert snapshot()["scenario"] == "Cold wave"
    post("ack", 2)
    row = snapshot()["rows"][0]
    assert row["ack"] and not row["help"]
    post("help", 3, category="Blankets")
    row = snapshot()["rows"][0]
    assert row["ack"] and row["help"] == ["Blankets"]
    publish(post("jobs", 4)["id"], 5)
    post("approve", 5, reviewed=True)
    assert snapshot()["approved"]
    job = post("closure", 6)["job"]
    assert snapshot()["closed"] and not snapshot()["approved"]
    state = publish(job, 8)
    assert state["closed"] and state["rows"][0]["help"] == ["Blankets"]
    return {"mode": "LOCAL DRILL", "households": len(state["rows"]), "trace": trace}


def browser(event, db, table, context):
    from fastapi import HTTPException
    from pydantic import ValidationError

    path = event["rawPath"]
    role = event["headers"].get("authorization", "").removeprefix("Bearer ")
    if role not in ("coordinator", "household", "volunteer", "backup") or not (
        path.startswith(("/api/v1/drills/current/", "/api/v1/jobs"))
        or path
        in (
            "/api/v1/inbox",
            "/api/v1/streets",
            "/api/v1/notifications",
            "/api/v1/position",
            "/api/v1/subject",
        )
    ):
        return [403, {"message": "Unavailable in SAM drill"}]
    try:
        with patch.object(cloud, "authenticate", return_value=(role, role)):
            result = cloud.dispatch(event, db, table)
        if event["requestContext"]["http"]["method"] == "POST":
            job = result["data"].get("id" if path == "/api/v1/jobs" else "job")
            if job:
                cloud.execute(db, table, job)
            print(
                context.aws_request_id,
                path,
                cloud.read(db, table, "STATE")["version"],
                flush=True,
            )
        return [200, result]
    except HTTPException as exc:
        return [exc.status_code, {"message": exc.detail}]
    except (ValidationError, ValueError, KeyError):
        return [422, {"message": "Invalid drill input"}]
