"""Run only against disposable DynamoDB Local, no cloud credentials."""

import json
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import boto3
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

from backend import cloud


def run():
    db = boto3.client(
        "dynamodb",
        endpoint_url="http://127.0.0.1:18000",
        region_name="ap-south-1",
        aws_access_key_id="local",
        aws_secret_access_key="local",
    )
    table = "drill" + uuid.uuid4().hex
    db.create_table(
        TableName=table,
        KeySchema=[
            {"AttributeName": "pk", "KeyType": "HASH"},
            {"AttributeName": "sk", "KeyType": "RANGE"},
        ],
        AttributeDefinitions=[
            {"AttributeName": k, "AttributeType": "S"} for k in ("pk", "sk")
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    os.environ.update(
        ISSUER="https://example.invalid",
        CLIENT_ID="fixture",
        SUBJECTS=json.dumps({"resident": "household"}),
    )
    cloud.verifier = lambda issuer: SimpleNamespace(
        get_signing_key_from_jwt=lambda token: SimpleNamespace(key=private.public_key())
    )
    now = int(time.time())
    claims = {
        "sub": "resident",
        "client_id": "fixture",
        "token_use": "access",
        "iat": now,
        "exp": now + 300,
        "iss": os.environ["ISSUER"],
    }

    def operation(i):
        headers = {
            "authorization": "Bearer " + jwt.encode(claims, private, algorithm="RS256"),
            "if-match": "1",
            "idempotency-key": str(uuid.uuid4()),
        }
        event = {
            "headers": headers,
            "body": "{}",
            "requestContext": {"http": {"method": "POST"}},
            "rawPath": "/api/v1/drills/current/ack",
        }
        try:
            return cloud.dispatch(event, db, table), event
        except HTTPException as e:
            assert e.status_code == 409
            return None

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(operation, range(20)))
    success = [r for r in results if r]
    assert len(success) == 1
    result, event = success[0]
    assert cloud.dispatch(event, db, table) == result
    items = db.scan(TableName=table)["Items"]
    assert len([i for i in items if i["sk"]["S"].startswith("OP#")]) == 1
    pointer = cloud.read(db, table, "STATE")
    assert cloud.restore(db, table, pointer)["rows"][0]["ack"]
    op = next(item for item in items if item["sk"]["S"].startswith("OP#"))
    good = {"messageId": "1", "body": json.dumps({"dynamodb": {"NewImage": op}})}
    bad = {"messageId": "2", "body": "invalid"}
    assert cloud.batch([good, good, bad], db, table) == {
        "batchItemFailures": [{"itemIdentifier": "2"}]
    }
    assert db.scan(TableName=table)["Count"] == len(items) + 1

    def submit(revision=2):
        identifier = str(uuid.uuid4())
        headers = {"idempotency-key": identifier, "if-match": str(revision)}
        cloud.jobs(
            db, table, "/api/v1/jobs", "POST", headers, "coordinator", "test", revision
        )
        return identifier

    cancelled = submit()
    path = "/api/v1/jobs/" + cancelled
    for role in ("household", "volunteer"):
        try:
            cloud.jobs(db, table, path, "GET", {}, role, "test", 2)
        except HTTPException as exc:
            assert exc.status_code == 403
        else:
            raise AssertionError
    old = cloud.current_job(db, table, cancelled)
    cloud.jobs(db, table, path + "/cancel", "POST", {}, "coordinator", "test", 2)
    assert not cloud.transition(db, table, old, "succeeded", pointer)
    assert cloud.execute(db, table, cancelled)
    stale = submit(1)
    assert cloud.execute(db, table, stale)
    assert cloud.current_job(db, table, stale)["phase"]["S"] == "stale"
    expired = submit()
    row = cloud.current_job(db, table, expired)
    row["deadline"] = cloud.number(1)
    db.put_item(TableName=table, Item=row)
    assert cloud.current_job(db, table, expired)["phase"]["S"] == "failed"
    print("Cancellation fence, role denial, stale and timeout passed")
    from backend.drill import plan, road_seed, valid

    for n in (100, 500, 1000):
        body = road_seed(17, n)
        body["route"] = plan(body)
        assert valid(body)
        staged = cloud.stage(db, table, body, 3, pointer)
        assert cloud.read(db, table, "STATE") == pointer
        assert cloud.restore(db, table, staged) == json.loads(json.dumps(body))
        manifest = json.loads(staged["manifest"]["S"])
        sizes = [
            len(json.dumps(cloud.read(db, table, sk)).encode())
            for sk in manifest.values()
        ]
        assert max(sizes) < 400 * 1024
        print(
            n,
            "Delhi households",
            len(sizes),
            "pages, largest wire bytes",
            max(sizes),
            "pointer bytes",
            len(json.dumps(staged)),
        )
    os.environ.update(
        SUBJECTS=json.dumps({"operator": "coordinator", "resident": "household"}),
        WARNINGLOOP_OSM=str(cloud.SOURCE),
    )
    for version, action in enumerate(["large", "plan", "approve", "closure"], start=2):
        event["headers"] = {
            "authorization": "Bearer "
            + jwt.encode({**claims, "sub": "operator"}, private, algorithm="RS256"),
            "if-match": str(version),
            "idempotency-key": str(uuid.uuid4()),
        }
        event["body"] = json.dumps({"reviewed": True})
        event["rawPath"] = "/api/v1/drills/current/" + action
        if action == "plan":
            event["rawPath"] = "/api/v1/jobs"
        result = cloud.dispatch(event, db, table)
        assert cloud.dispatch(event, db, table) == result
        if action in ("plan", "closure"):
            identifier = result["data"].get("job") or result["data"]["id"]
            row = cloud.current_job(db, table, identifier)
            assert row["phase"]["S"] == "queued"
            if action == "closure":
                inbox = cloud.dispatch(
                    {
                        "headers": event["headers"],
                        "rawPath": "/api/v1/inbox",
                        "requestContext": {"http": {"method": "GET"}},
                    },
                    db,
                    table,
                )["data"]
                assert inbox["replanStatus"] == "queued"
                assert not inbox["route"] and not inbox["approved"]
            if action == "plan":
                row.update(
                    attempt=cloud.number(1), lease=cloud.number(int(time.time()) + 100)
                )
                running = cloud.transition(db, table, row, "running")
                assert not cloud.execute(db, table, identifier)
                running["lease"] = cloud.number(0)
                cloud.transition(db, table, running, "running")
            envelope = {
                "messageId": "3",
                "body": json.dumps({"dynamodb": {"NewImage": row}}),
            }
            assert not cloud.consume([envelope, envelope], db, table)[
                "batchItemFailures"
            ]
            assert cloud.current_job(db, table, identifier)["phase"]["S"] == "succeeded"
            if action == "closure":
                version += 1
        assert int(cloud.read(db, table, "STATE")["version"]["N"]) == version + 1
        current = cloud.restore(db, table, cloud.read(db, table, "STATE"))
        assert current["roads"] and len(current["rows"]) == 1000
        if action != "large":
            assert valid(current)
        assert current["approved"] == (action == "approve")
    print(
        "Signed coordinator large Delhi reset, plan, approval and closure with replay passed"
    )
    print(
        "DynamoDB Local: 20 writes, one winner, replay stable, 1 audit after duplicate, malformed batch item isolated. Synthetic signed JWT and SQS envelope."
    )


if __name__ == "__main__":
    run()
