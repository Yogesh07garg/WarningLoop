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
    port = 8000 if os.getenv("DDB_SIDECAR") == "1" else 18000
    db = boto3.client(
        "dynamodb",
        endpoint_url=f"http://127.0.0.1:{port}",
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

    def contend(_):
        try:
            cloud.admit(db, table, "race", 5)
            return True
        except HTTPException as exc:
            assert exc.status_code == 429
            return False

    with ThreadPoolExecutor(8) as pool:
        assert sum(pool.map(contend, range(24))) == 5
    print("Atomic allowance: exactly five of 24 admitted")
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
    with ThreadPoolExecutor(8) as pool:
        copies = list(pool.map(lambda _: cloud.dispatch(event, db, table), range(20)))
    assert all(copy == result for copy in copies)
    os.environ["SUBJECTS"] = json.dumps(
        {"resident": "household", "second": "household"}
    )

    def scope(sub):
        token = jwt.encode({**claims, "sub": sub}, private, algorithm="RS256")
        request = {
            "rawPath": "/api/v1/inbox",
            "requestContext": {"http": {"method": "GET"}},
            "headers": {"authorization": "Bearer " + token},
        }
        full = cloud.dispatch(request, db, table)
        request["headers"]["x-inbox-tag"] = full["inboxTag"]
        small = cloud.dispatch(request, db, table)
        assert small["unchanged"] and "data" not in small
        return full["storageScope"]

    assert scope("resident") == scope("resident") != scope("second")
    os.environ["SUBJECTS"] = json.dumps({"resident": "household"})
    print("20 same-key retries stable and offline account scopes distinct")
    assert cloud.read(db, table, "LIMIT#household")["usedUnits"] == cloud.number(
        len(results) + 1 + len(copies)
    )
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
    assert db.scan(TableName=table)["Count"] == len(items) + 2
    assert cloud.read(db, table, "LIMIT#audit")["usedUnits"] == cloud.number(2)

    from backend.redrive import inspect_message, replay

    stream = "fixture-stream"

    def envelope(row):
        return {
            "MessageId": str(uuid.uuid4()),
            "Body": json.dumps(
                {
                    "eventName": "INSERT",
                    "eventSourceARN": stream,
                    "dynamodb": {"Keys": cloud.key(row["sk"]["S"]), "NewImage": row},
                }
            ),
        }

    audit_message = envelope(op)
    review, _ = inspect_message(db, table, audit_message, stream)
    assert review["kind"] == "audit"
    for _ in range(2):
        assert (
            replay(db, table, audit_message, stream, approved=review["review"])
            == "audit confirmed"
        )
    assert (
        len(
            [
                r
                for r in db.scan(TableName=table)["Items"]
                if r["sk"]["S"].startswith("AUDIT#")
            ]
        )
        == 1
    )
    for source, approval in [("wrong", review["review"]), (stream, "invalid")]:
        try:
            replay(db, table, audit_message, source, approved=approval)
        except ValueError:
            continue
        raise AssertionError("Unreviewed message accepted")

    def submit(revision=2):
        identifier = str(uuid.uuid4())
        headers = {"idempotency-key": identifier, "if-match": str(revision)}
        cloud.jobs(
            db, table, "/api/v1/jobs", "POST", headers, "coordinator", "test", revision
        )
        return identifier

    dead_id = submit()
    dead_row = cloud.current_job(db, table, dead_id)
    dead_row["dispatchAfter"] = cloud.number(0)
    db.put_item(TableName=table, Item=dead_row)
    dead_message = envelope(dead_row)
    review, _ = inspect_message(db, table, dead_message, stream)
    assert review["kind"] == "planning"
    assert replay(
        db, table, dead_message, stream, approved=review["review"]
    ).startswith("queued")
    try:
        replay(db, table, dead_message, stream, approved=review["review"])
    except ValueError:
        pass
    else:
        raise AssertionError("Repeated planner replay")
    assert cloud.transition(
        db, table, cloud.current_job(db, table, dead_id), "cancelled"
    )
    print(
        "Mixed DLQ: scoped audit deduplication, rejected mismatch, single job redispatch"
    )
    cancelled = submit()
    lost = cloud.current_job(db, table, cancelled)
    lost["dispatchAfter"] = cloud.number(0)
    db.put_item(TableName=table, Item=lost)
    with ThreadPoolExecutor(4) as pool:
        retries = list(
            pool.map(
                lambda _: cloud.current_job(db, table, cancelled, reconcile=True),
                range(4),
            )
        )
    assert all(r["recoveries"] == cloud.number(1) for r in retries)
    assert len({r["token"]["S"] for r in retries}) == 1
    assert not cloud.transition(db, table, lost, "running")
    print("Lost delivery: four polls, one conditional recovery, old claim fenced")
    recovered = cloud.current_job(db, table, cancelled)
    recovered["dispatchAfter"] = cloud.number(0)
    db.put_item(TableName=table, Item=recovered)
    assert cloud.maintain(db, table)["checked"] >= 1
    cloud.maintain(db, table)
    assert cloud.current_job(db, table, cancelled)["recoveries"] == cloud.number(2)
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
                for _ in range(2):
                    version += 1
                    event["headers"].update(
                        {"if-match": str(version), "idempotency-key": str(uuid.uuid4())}
                    )
                    assert cloud.dispatch(event, db, table)["data"]["job"] == identifier
                assert not cloud.transition(db, table, row, "running")
                assert cloud.current_job(db, table, identifier)[
                    "revision"
                ] == cloud.number(version + 1)
                print("Three closures coalesced, original claim fenced")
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
            started = time.perf_counter()
            assert not cloud.consume([envelope, envelope], db, table)[
                "batchItemFailures"
            ]
            print(
                action,
                "queue pair seconds",
                round(time.perf_counter() - started, 3),
                flush=True,
            )
            assert cloud.current_job(db, table, identifier)["phase"]["S"] == "succeeded"
            if action == "closure":
                version += 1
        assert int(cloud.read(db, table, "STATE")["version"]["N"]) == version + 1
        current = cloud.restore(db, table, cloud.read(db, table, "STATE"))
        assert current["roads"] and len(current["rows"]) == 1000
        if action != "large":
            assert valid(current)
        assert current["approved"] == (action == "approve")
        if action == "approve":
            verify_positions(db, table, version + 1)
            verify_channel(db, table, version + 1)
    verify_webhooks(db, table)
    print(
        "Signed coordinator large Delhi reset, plan, approval and closure with replay passed"
    )
    print(
        "DynamoDB Local: 20 writes, one winner, replay stable, 1 audit after duplicate, malformed batch item isolated. Synthetic signed JWT and SQS envelope."
    )


def verify_channel(db, table, version):
    from datetime import UTC, datetime, timedelta
    from unittest.mock import patch

    from backend import alerts, channel

    state = cloud.read(db, table, "STATE")
    now = datetime.now(UTC)
    xml = f"""<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2">
    <identifier>test</identifier><sender>fixture</sender><sent>{(now - timedelta(minutes=1)).isoformat()}</sent>
    <status>Actual</status><msgType>Alert</msgType><scope>Public</scope><info>
    <event>Fixture only</event><severity>Severe</severity><expires>{(now + timedelta(hours=1)).isoformat()}</expires>
    <area><areaDesc>Test</areaDesc><polygon>27,76 30,76 30,79 27,79 27,76</polygon></area></info></alert>"""
    record = alerts.parse(xml.encode(), "fixture")

    def sample(snapshot):
        snapshot.update(
            attempt=time.time(),
            stale=False,
            history=[record],
            verified=record["digest"],
        )
        return snapshot

    def call(role, action="", expected=version):
        path = (
            "/api/v1/alerts/import" if action == "preview" else "/api/v1/notifications"
        )
        body = json.dumps(
            {"action": action, "reviewed": True, "digest": record["digest"]}
        )
        return channel.notices(
            db,
            table,
            state,
            version,
            role,
            path,
            "POST" if action else "GET",
            {"body": body},
            {"if-match": str(expected)},
        )["data"]

    for role, action, expected, status in (
        ("volunteer", "", version, 403),
        ("household", "activate", version, 403),
        ("household", "subscribe", version - 1, 409),
    ):
        try:
            call(role, action, expected)
        except HTTPException as exc:
            assert exc.status_code == status
        else:
            raise AssertionError("Unauthorized or stale notice accepted")
    assert call("household", "subscribe")["changed"] == 1
    with patch.object(alerts, "refresh_snapshot", sample):
        tick = cloud.source_tick(db, table)
        assert tick["stale"] is False and cloud.read(
            db, table, "AUDIT#" + tick["source"]
        )
        assert cloud.source_tick(db, table)["source"] == "cooldown"
        assert not call("household")["records"]
        call("coordinator", "preview")
    assert call("coordinator", "activate")["changed"] == 1
    assert call("coordinator", "activate")["changed"] == 0
    assert call("household")["records"][0]["status"] == "Active"
    call("coordinator", "cancel")
    assert call("household")["records"][0]["status"] == "Withdrawn"
    call("household", "withdraw")
    assert not call("household")["records"]
    print(
        "CAP fixture: role and revision denial, consent, targeting, duplicate, withdrawal passed"
    )


def verify_positions(db, table, version):
    state = cloud.read(db, table, "STATE")
    now = int(time.time() * 1000)

    def call(role, method, stamp=now):
        body = {
            "consent": True,
            "latitude_cell": 0,
            "longitude_cell": 0,
            "observed": stamp,
            "accuracy": 50,
        }
        return cloud.position(
            db,
            table,
            state,
            version,
            role,
            method,
            {"if-match": str(version)},
            {"body": json.dumps(body)},
        )

    def denied(role, method, status, stamp=now):
        try:
            call(role, method, stamp)
        except HTTPException as exc:
            assert exc.status_code == status
        else:
            raise AssertionError("Expected denial")

    denied("household", "POST", 403)
    denied("volunteer", "GET", 403)
    denied("volunteer", "POST", 422, now - 31000)
    call("volunteer", "POST")
    denied("volunteer", "POST", 409)
    assert "volunteer" in call("coordinator", "GET")["data"]
    call("volunteer", "DELETE")
    denied("volunteer", "POST", 409)
    assert not call("coordinator", "GET")["data"]
    print("GPS scope, age, replay and revocation verified")


def verify_webhooks(db, table):
    import hmac
    import zlib
    from unittest.mock import patch

    from backend import channel, main

    def snapshot():
        return cloud.read(db, table, "STATE")

    state = snapshot()
    import httpx

    from backend.delivery import Destination

    version = int(state["version"]["N"])
    now = int(time.time())
    telegram_codes = []

    def send(request):
        data = json.loads(request.content)
        if "chat_id" in data:
            telegram_codes.append(
                data["reply_markup"]["inline_keyboard"][0][0]["callback_data"]
            )
            return httpx.Response(200, json={"ok": True, "result": {"message_id": 10}})
        assert all(
            len(b["reply"]["title"]) <= 20
            for b in data["interactive"]["action"]["buttons"]
        )
        return httpx.Response(200, json={"messages": [{"id": "mid"}]})

    for dest in (
        Destination("telegram", "17", "1:test", now + 600),
        Destination("whatsapp", "18", "fixture", now + 600, "19", "v23.0", now + 600),
    ):

        def exercise(target):
            return channel.operator_delivery(
                db,
                table,
                target,
                version,
                authorized=True,
                transport=httpx.MockTransport(send),
            )

        assert exercise(dest) == "SENT_TO_PROVIDER"
        assert exercise(dest) == "NOT_CLAIMED"
    assert len(telegram_codes) == 1
    payload = zlib.decompress(cloud.read(db, table, "CHANNEL")["payload"]["B"])
    assert telegram_codes[0].encode() not in payload
    assert b"1:test" not in payload

    def call(provider, body, signature):
        return cloud.dispatch(
            {
                "rawPath": "/api/v1/webhooks/" + provider,
                "headers": {
                    "x-telegram-bot-api-secret-token": signature,
                    "x-hub-signature-256": signature,
                },
                "requestContext": {"http": {"method": "POST"}},
                "body": body,
            },
            db,
            table,
        )

    def denied(fn, status):
        try:
            fn()
        except HTTPException as exc:
            assert exc.status_code == status
        else:
            raise AssertionError("Expected denial")

    telegram = json.dumps(
        {
            "callback_query": {
                "message": {"chat": {"type": "private", "id": 17}},
                "from": {"id": 17},
                "data": telegram_codes[0],
            }
        }
    )
    meta = json.dumps(
        {
            "entry": [
                {
                    "changes": [
                        {
                            "value": {
                                "statuses": [
                                    {
                                        "recipient_id": "18",
                                        "id": "mid",
                                        "status": "delivered",
                                    }
                                ]
                            }
                        }
                    ]
                }
            ]
        }
    )
    signature = "sha256=" + hmac.digest(b"fixture", meta.encode(), "sha256").hex()
    with (
        patch.dict(os.environ, CALLBACK_CONFIG="ssm"),
        patch.object(main, "callback_secret", return_value="fixture"),
    ):
        denied(lambda: call("whatsapp", meta, "bad"), 403)
        assert call("whatsapp", meta, signature)["outcome"] == "DELIVERED"
        assert call("whatsapp", meta, signature)["outcome"] == "duplicate"
        assert snapshot() == state
        assert call("telegram", telegram, "fixture")["outcome"] == "recorded"
        assert call("telegram", telegram, "fixture")["outcome"] == "duplicate"
        assert int(snapshot()["version"]["N"]) == version + 1

        def subject(method, role="household", expected=version + 1):
            return channel.notices(
                db,
                table,
                snapshot(),
                int(snapshot()["version"]["N"]),
                role,
                "/api/v1/subject",
                method,
                {},
                {"x-confirm": "erase", "if-match": str(expected)},
            )["data"]

        denied(lambda: subject("GET", "volunteer"), 403)
        denied(lambda: subject("DELETE", expected=version), 409)
        assert subject("GET")["responses"]["ack"]
        assert ("whatsapp", "DELIVERED") in subject("GET")["delivery"]
        before = cloud.restore(db, table, snapshot())
        assert not before["approved"] and before["pendingPlan"]
        assert subject("DELETE")["erased"]
        assert not subject("GET")["responses"]["ack"]
        assert not subject("GET")["delivery"]
        denied(lambda: call("telegram", telegram, "fixture"), 409)
        assert cloud.execute(db, table, before["pendingPlan"])
        assert (
            cloud.current_job(db, table, before["pendingPlan"])["phase"]["S"] == "stale"
        )
        print(
            "Signed synthetic Meta status, forged event denial, Telegram replay, scoped export, active erasure and stale plan passed"
        )

    live = cloud.read(db, table, "STATE")
    assert "rollback" not in live
    active = cloud.restore(db, table, live)
    assert not active["rows"][0]["factors"] and active["paused"]
    assert not active.get("pendingPlan") and not active["summary"]
    assert all(leg["id"] != 0 for leg in active["route"])
    for suffix, age in (("orphan", 700), ("fresh", 0), ("rollback", 700)):
        db.put_item(
            TableName=table,
            Item={
                **cloud.key("PAGE#" + suffix),
                "staged": cloud.number(int(time.time()) - age),
            },
        )
    live["rollback"] = {"S": json.dumps({"test": "PAGE#rollback"})}
    db.put_item(TableName=table, Item=live)
    cursor = None
    while True:
        _, cursor = cloud.reclaim(db, table, cursor)
        if not cursor:
            break
    assert not cloud.read(db, table, "PAGE#orphan")
    assert cloud.read(db, table, "PAGE#fresh")
    assert cloud.read(db, table, "PAGE#rollback")
    assert cloud.restore(db, table, live) == active
    expired = str(uuid.uuid4())
    record = cloud.insert_job(db, table, expired, 1)["Put"]
    record["Item"]["expires"] = cloud.number(1)
    db.put_item(**record)
    denied(lambda: cloud.current_job(db, table, expired), 404)
    print(
        "Paged sweep retained current, rollback and fresh staging. Expired job hidden before TTL."
    )


if __name__ == "__main__":
    run()
