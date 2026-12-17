"""Single synthetic drill deployment. Explicit subject bindings, never local session tokens."""

import base64
import hashlib
import json
import os
import time
import uuid
from functools import lru_cache

import boto3
import jwt
from botocore.exceptions import ClientError
from fastapi import HTTPException
from pydantic import ValidationError

from .drill import seed, valid
from .main import Action, CoarseFix, act, check_share, reply, scoped
from .roads import SOURCE


@lru_cache(maxsize=1)
def verifier(issuer):
    return jwt.PyJWKClient(issuer + "/.well-known/jwks.json", timeout=4)


def authenticate(bearer):
    issuer = os.environ["ISSUER"]
    client = os.environ["CLIENT_ID"]
    if not bearer.startswith("Bearer ") or len(bearer) > 8192:
        raise HTTPException(401, "Access token required")
    token = bearer[7:]
    try:
        key = verifier(issuer).get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            issuer=issuer,
            options={
                "require": ["exp", "iat", "iss", "sub", "client_id", "token_use"],
                "verify_aud": False,
            },
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(401, "Invalid credential") from exc
    # Cognito access tokens identify their app client in client_id.
    if (
        claims["token_use"] != "access"
        or claims["client_id"] != client
        or claims.get("aud", client) != client
    ):
        raise HTTPException(401, "Wrong client")
    role = json.loads(os.environ["SUBJECTS"]).get(claims["sub"])
    if role not in ("coordinator", "volunteer", "backup", "household"):
        raise HTTPException(403, "Not assigned")
    return role, hashlib.sha256(claims["sub"].encode()).hexdigest()


def key(sk):
    return {"pk": {"S": "DRILL#WINTER"}, "sk": {"S": sk}}


def read(db, table, sk):
    return db.get_item(TableName=table, Key=key(sk), ConsistentRead=True).get("Item")


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def stage(db, table, body, version, previous=None):
    """Immutable pages become visible only through the conditional STATE transaction."""
    data = dict(body)
    rows = data.pop("rows")
    resources = {
        "plan": {"route": data.pop("route"), "summary": data.pop("summary", None)},
        "exercise": data,
    }
    resources.update(
        {f"households/{i:06d}": rows[i : i + 50] for i in range(0, len(rows), 50)}
    )
    manifest = {}
    old = (
        json.loads(previous["manifest"]["S"])
        if previous and "manifest" in previous
        else {}
    )
    for name, value in resources.items():
        payload = encoded(value)
        if len(payload.encode()) > 350_000:
            raise HTTPException(413, "Resource exceeds staging limit")
        sk = "PAGE#" + name + "#" + hashlib.sha256(payload.encode()).hexdigest()
        manifest[name] = sk
        if old.get(name) == sk:
            continue
        # Refresh the staging lease even if an abandoned writer used this hash.
        db.put_item(
            TableName=table,
            Item={
                **key(sk),
                "body": {"S": payload},
                "staged": number(int(time.time())),
            },
        )
    pointer = encoded(manifest)
    if len(pointer) > 100_000:
        raise HTTPException(413, "Manifest exceeds staging limit")
    return {
        **key("STATE"),
        "epoch": (previous or {}).get("epoch", number(1)),
        "version": {"N": str(version)},
        "manifest": {"S": pointer},
        "rollback": (previous or {}).get("manifest", {"S": "{}"}),
    }


def reclaim(db, table, cursor=None):
    """One operator maintenance batch. Never grant DeleteItem to request handlers."""
    state = read(db, table, "STATE")
    if not state or "manifest" not in state:
        return 0, None
    keep = {
        sk
        for field in ("manifest", "rollback")
        if field in state
        for sk in json.loads(state[field]["S"]).values()
    }
    # All writers finish within 90 s. A repeated hash refreshes staged before
    # publication. The transaction fences both a concurrent refresh and commit.
    cutoff = number(int(time.time()) - 600)
    page = db.query(
        TableName=table,
        ConsistentRead=True,
        Limit=8,
        KeyConditionExpression="pk=:pk AND begins_with(sk,:prefix)",
        ExpressionAttributeValues={":pk": key("")["pk"], ":prefix": {"S": "PAGE#"}},
        ProjectionExpression="sk, staged",
        **({"ExclusiveStartKey": cursor} if cursor else {}),
    )
    count = 0
    for row in page["Items"]:
        sk = row["sk"]["S"]
        if sk in keep or int(row.get("staged", number(0))["N"]) >= int(cutoff["N"]):
            continue
        db.transact_write_items(
            TransactItems=[
                {
                    "ConditionCheck": {
                        "TableName": table,
                        "Key": key("STATE"),
                        "ConditionExpression": "#v=:v",
                        "ExpressionAttributeNames": {"#v": "version"},
                        "ExpressionAttributeValues": {":v": state["version"]},
                    }
                },
                {
                    "Delete": {
                        "TableName": table,
                        "Key": key(sk),
                        "ConditionExpression": "attribute_not_exists(staged) OR staged < :cutoff",
                        "ExpressionAttributeValues": {":cutoff": cutoff},
                    }
                },
            ]
        )
        count += 1
    return count, page.get("LastEvaluatedKey")


def restore(db, table, state):
    if not state:
        return seed()
    if "manifest" not in state:
        return json.loads(state["body"]["S"])
    resources = {}
    for name, sk in json.loads(state["manifest"]["S"]).items():
        item = read(db, table, sk)
        if (
            not item
            or sk
            != "PAGE#"
            + name
            + "#"
            + hashlib.sha256(item["body"]["S"].encode()).hexdigest()
        ):
            raise HTTPException(503, "Incomplete exercise snapshot")
        resources[name] = json.loads(item["body"]["S"])
    body = resources.pop("exercise")
    body.update(resources.pop("plan"))
    body["rows"] = [r for name in sorted(resources) for r in resources[name]]
    return body


def admit(db, table, bucket, limit):
    """Charge before work. A crash can waste capacity but cannot return it twice."""
    try:
        db.update_item(
            TableName=table,
            Key=key("LIMIT#" + bucket),
            UpdateExpression="ADD usedUnits :one",
            ConditionExpression="attribute_not_exists(usedUnits) OR usedUnits < :limit",
            ExpressionAttributeValues={":one": number(1), ":limit": number(limit)},
        )
    except db.exceptions.ConditionalCheckFailedException as exc:
        raise HTTPException(429, "Drill workload allowance exhausted") from exc


def dispatch(event, db, table):
    headers = {k.lower(): v for k, v in event["headers"].items()}
    path = event["rawPath"]
    method = event["requestContext"]["http"]["method"]
    # Separate revocation capacity from reads and unauthenticated provider traffic.
    if method == "DELETE" and path in ("/api/v1/subject", "/api/v1/position"):
        admit(db, table, "revoke", 100)
    elif path.startswith("/api/v1/webhooks/"):
        admit(db, table, "callbacks", 400)
    elif method == "POST" and path in (
        "/api/v1/drills/current/ack",
        "/api/v1/drills/current/help",
    ):
        role, subject = authenticate(headers.get("authorization", ""))
        if role != "household":
            raise HTTPException(403, "Household only")
        admit(db, table, "household", 500)
    else:
        admit(db, table, "api", 19000)
    if path in ("/api/v1/webhooks/telegram", "/api/v1/webhooks/whatsapp"):
        from .channel import webhook

        return webhook(db, table, path, method, event, headers)
    role, subject = authenticate(headers.get("authorization", ""))
    if path == "/api/v1/streets" and method == "GET":
        from .main import street_layer

        return street_layer(role)
    state = read(db, table, "STATE")
    version = int(state["version"]["N"]) if state else 1
    if path in ("/api/v1/subject", "/api/v1/notifications", "/api/v1/alerts/import"):
        from .channel import notices

        return notices(db, table, state, version, role, path, method, event, headers)
    if path.startswith("/api/v1/jobs"):
        return jobs(db, table, path, method, headers, role, subject, version)
    if path == "/api/v1/position":
        return position(db, table, state, version, role, method, headers, event)
    if path == "/api/v1/inbox" and method == "GET":
        scope = hashlib.sha256(
            encoded([table, os.environ["ISSUER"], subject, role]).encode()
        ).hexdigest()
        fingerprint = hashlib.sha256(encoded([scope, state]).encode()).hexdigest()
        if headers.get("x-inbox-tag") == fingerprint:
            return {"unchanged": True, "storageScope": scope, "version": version}
    body = restore(db, table, state)
    roads_enabled = bool(os.getenv("WARNINGLOOP_OSM")) and SOURCE.is_file()
    if path == "/api/v1/inbox" and method == "GET":
        if role == "coordinator":
            body["roadAsset"] = roads_enabled
        pending = body.pop("pendingPlan", None)
        if pending:
            # Preserve previous assignments for optimization only.
            body.update(route=[], summary=None, approved=False)
            if role == "coordinator":
                job = read(db, table, "JOB#" + pending)
                body["replanStatus"] = (
                    current_job(db, table, pending, reconcile=True)["phase"]["S"]
                    if job and int(job["expires"]["N"]) > time.time()
                    else "expired"
                )
        result = scoped(body, role, version)
        # Separate offline queues even when two accounts share the same role.
        result["storageScope"] = scope
        # A queued job changes phase independently of the drill pointer.
        if not pending:
            result["inboxTag"] = fingerprint
        return result
    if not path.startswith("/api/v1/drills/current/") or method != "POST":
        raise HTTPException(404, "Unknown operation")
    action = path.split("/")[-1]
    if action in ("large", "delhi") and not roads_enabled:
        raise HTTPException(409, "Road asset unavailable on hosted drill")
    raw = event.get("body") or ""
    if len(raw) > 8192:
        raise HTTPException(413, "Oversized operation")
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw, validate=True)
    data = Action.model_validate_json(raw)
    expected = int(headers["if-match"])
    op = "OP#" + subject + "#" + str(uuid.UUID(headers["idempotency-key"]))
    signature = hashlib.sha256(
        json.dumps(
            [
                action,
                expected,
                role,
                data.model_dump(
                    exclude=set()
                    if action == "schedule"
                    else {"segment", "delay", "duration"}
                ),
            ]
        ).encode()
    ).hexdigest()

    def replay(item):
        if role == "household" and expected < int(
            (state or {}).get("epoch", number(1))["N"]
        ):
            raise HTTPException(
                409, "Response belongs to a previous drill or erased history"
            )
        if int(item["expires"]["N"]) <= time.time():
            raise HTTPException(409, "Operation expired")
        if item["digest"]["S"] != signature:
            raise HTTPException(409, "Operation reused")
        return json.loads(item["result"]["S"])

    existing = read(db, table, op)
    if existing:
        return replay(existing)
    if version != expected:
        raise HTTPException(409, "Refresh drill")
    if action == "plan":
        raise HTTPException(409, "Use the jobs endpoint")

    def defer(snapshot):
        snapshot["pendingPlan"] = str(uuid.uuid4())
        return snapshot["route"]

    before = body.get("pendingPlan")
    if action == "approve" and before:
        raise HTTPException(409, "Wait for a validated proposal")
    act(body, role, action, data, defer)
    pending = body.get("pendingPlan")
    job_write = None
    if pending:
        pending, job_write = replan_write(db, table, before, version + 1)
        body["pendingPlan"] = pending
    result = reply({"mode": "DRILL", "action": action}, version + 1)
    if pending:
        result["data"]["job"] = pending
    event_item = {
        **key(op),
        "digest": {"S": signature},
        "result": {"S": json.dumps(result)},
        "expires": {"N": str(int(time.time()) + 604800)},
    }
    record = stage(db, table, body, version + 1, state)
    if action in ("reset", "delhi", "large"):
        record["epoch"] = number(version + 1)
    put = {
        "TableName": table,
        "Item": record,
        "ConditionExpression": "attribute_not_exists(pk)",
    }
    if state:
        put.update(
            ConditionExpression="#v=:v",
            ExpressionAttributeNames={"#v": "version"},
            ExpressionAttributeValues={":v": {"N": str(version)}},
        )
    try:
        db.transact_write_items(
            TransactItems=[
                {"Put": put},
                *([job_write] if job_write else []),
                {
                    "Put": {
                        "TableName": table,
                        "Item": event_item,
                        "ConditionExpression": "attribute_not_exists(pk)",
                    }
                },
            ]
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "TransactionCanceledException":
            raise
        duplicate = read(db, table, op)
        if duplicate:
            return replay(duplicate)
        if any(
            r.get("Code") == "ConditionalCheckFailed"
            for r in exc.response.get("CancellationReasons", [])
        ):
            raise HTTPException(409, "Concurrent change") from exc
        raise
    return result


def queue_image(record):
    """Accept a single stream change, including Pipes singleton arrays."""
    event = json.loads(record["body"])
    if isinstance(event, list) and len(event) == 1:
        event = event[0]
    if not isinstance(event, dict):
        raise TypeError("Expected one stream event")
    image = event["dynamodb"]["NewImage"]
    if "Keys" in event["dynamodb"] and event["dynamodb"]["Keys"] != key(
        image["sk"]["S"]
    ):
        raise ValueError("Mismatched stream keys")
    return image


def batch(records, db, table):
    failed = []
    for record in records:
        try:
            row = queue_image(record)
            if row["pk"] != key("")["pk"] or not row["sk"]["S"].startswith("OP#"):
                raise ValueError("Wrong audit source")
            if int(row["expires"]["N"]) <= time.time():
                continue
            result = json.loads(row["result"]["S"])
            correlation = str(uuid.UUID(result["request_id"]))
            admit(db, table, "audit", 12000)
            db.put_item(
                TableName=table,
                Item={
                    **key("AUDIT#" + correlation),
                    "version": {"N": str(int(result["version"]))},
                    "expires": row["expires"],
                },
                ConditionExpression="attribute_not_exists(pk)",
            )
            print(json.dumps({"event": "audit_recorded", "request_id": correlation}))
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
                failed.append({"itemIdentifier": record["messageId"]})
        except (HTTPException, KeyError, TypeError, ValueError):
            failed.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failed}


def maintain(db, table):
    """Bound one tick by the cumulative 100-job ceiling and eight pages."""
    admit(db, table, "maintenance", 120)
    page = db.query(
        TableName=table,
        ConsistentRead=True,
        Limit=100,
        KeyConditionExpression="pk=:pk AND begins_with(sk,:prefix)",
        ExpressionAttributeValues={":pk": key("")["pk"], ":prefix": {"S": "JOB#"}},
        ProjectionExpression="sk, #phase, expires",
        ExpressionAttributeNames={"#phase": "phase"},
    )
    checked = 0
    for row in page["Items"]:
        if (
            row["phase"]["S"] not in ("queued", "running")
            or int(row["expires"]["N"]) <= time.time()
        ):
            continue
        try:
            current_job(db, table, row["sk"]["S"][4:], reconcile=True)
            checked += 1
        except HTTPException as exc:
            if exc.status_code != 404:
                raise
    checkpoint = key("MAINTENANCE")
    previous = read(db, table, "MAINTENANCE") or {}
    removed, cursor = reclaim(db, table, previous.get("cursor", {}).get("M"))
    if cursor:
        checkpoint["cursor"] = {"M": cursor}
    db.put_item(TableName=table, Item=checkpoint)
    return {"checked": checked, "removed": removed}


def source_tick(db, table):
    """Same projection and optimistic fence as a manual preview. Never activate."""
    from . import channel

    state = read(db, table, "STATE")
    if not state:
        return {"source": "no drill", "stale": True}
    existing = read(db, table, "CHANNEL")
    if existing and int(existing["expires"]["N"]) > time.time():
        import zlib

        prior = json.loads(zlib.decompress(existing["payload"]["B"])).get("source", {})
        if time.time() - prior.get("attempt", 0) <= 300 or time.time() < prior.get(
            "retryAt", 0
        ):
            return {
                "source": "cooldown",
                "stale": prior.get("stale", True)
                or time.time() - prior.get("checked", 0) > 600,
            }
    response = channel.notices(
        db,
        table,
        state,
        int(state["version"]["N"]),
        "coordinator",
        "/api/v1/alerts/import",
        "POST",
        {},
        {},
    )
    return {"source": response["request_id"], "stale": response["data"]["stale"]}


def handler(event, context):
    table = os.environ["TABLE"]
    if any(
        os.getenv(key, "ap-south-1") != "ap-south-1"
        for key in ("AWS_REGION", "AWS_DEFAULT_REGION")
    ):
        raise RuntimeError("Mumbai required")
    db = boto3.client("dynamodb", region_name="ap-south-1")
    if os.getenv("FUNCTION_KIND") == "maintenance":
        if event != {"task": "maintenance-v1"}:
            raise ValueError("Unexpected maintenance event")
        start = int(os.getenv("SUPERVISED_START", "0"))
        if not start or not start <= time.time() < start + 7200:
            return {"outside_window": True}
        result = maintain(db, table)
        if (
            os.getenv("SCHEDULED_SOURCE") == "on"
            and context.get_remaining_time_in_millis() > 18000
        ):
            result.update(source_tick(db, table))
        elif os.getenv("SCHEDULED_SOURCE") == "on":
            result.update(source="insufficient time", stale=True)
        print(
            json.dumps(
                {"event": "maintenance", "request_id": context.aws_request_id, **result}
            )
        )
        return result
    if "Records" in event:
        if os.getenv("FUNCTION_KIND") == "planner":
            return consume(event["Records"], db, table)
        return batch(event["Records"], db, table)
    try:
        payload = dispatch(event, db, table)
        status = 202 if event["rawPath"] == "/api/v1/jobs" else 200
    except HTTPException as exc:
        status, payload = exc.status_code, {"message": exc.detail}
    except (ValidationError, KeyError, ValueError, TypeError):
        status, payload = 422, {"message": "Invalid input or configuration"}
    except ClientError:
        status, payload = 503, {"message": "Storage unavailable"}
    print(
        json.dumps(
            {
                "event": "api",
                "status": status,
                "request_id": context.aws_request_id,
                "correlation": payload.get("request_id")
                if isinstance(payload, dict)
                else None,
            }
        )
    )
    plain = status == 200 and isinstance(payload, str)
    return {
        "statusCode": status,
        "headers": {
            "content-type": "text/plain" if plain else "application/json",
            "cache-control": "no-store",
        },
        "body": payload if plain else json.dumps(payload),
    }


def number(n):
    return {"N": str(n)}


def replan_write(db, table, before, revision):
    # A queued automatic job consumes only one grant for a burst. Claim and
    # publication both fence the token, so a concurrent worker wins or retries.
    row = read(db, table, "JOB#" + before) if before else None
    if (
        row
        and "owner" not in row
        and row["phase"]["S"] == "queued"
        and row["attempt"] == number(0)
        and row["revision"] == number(revision - 1)
        and int(row["deadline"]["N"]) > time.time() + 100
    ):
        updated = {
            **row,
            "revision": number(revision),
            "token": {"S": str(uuid.uuid4())},
        }
        return before, {
            "Put": {
                "TableName": table,
                "Item": updated,
                "ConditionExpression": "#t=:old",
                "ExpressionAttributeNames": {"#t": "token"},
                "ExpressionAttributeValues": {":old": row["token"]},
            }
        }
    identifier = str(uuid.uuid4())
    return identifier, insert_job(db, table, identifier, revision)


def insert_job(db, table, identifier, revision):
    admit(db, table, "jobs", 100)
    now = int(time.time())
    row = {
        **key("JOB#" + identifier),
        "revision": number(revision),
        "attempt": number(0),
        "phase": {"S": "queued"},
        "dispatchAfter": number(now + 120),
        "recoveries": number(0),
        "deadline": number(now + 1800),
        "expires": number(now + 604800),
        "token": {"S": str(uuid.uuid4())},
    }
    return {
        "Put": {
            "TableName": table,
            "Item": row,
            "ConditionExpression": "attribute_not_exists(pk)",
        }
    }


def transition(db, table, row, phase, pointer=None):
    updated = {**row, "phase": {"S": phase}, "token": {"S": str(uuid.uuid4())}}
    writes = [
        {
            "Put": {
                "TableName": table,
                "Item": updated,
                "ConditionExpression": "#t=:old",
                "ExpressionAttributeNames": {"#t": "token"},
                "ExpressionAttributeValues": {":old": row["token"]},
            }
        }
    ]
    if pointer:
        writes.append(
            {
                "Put": {
                    "TableName": table,
                    "Item": pointer,
                    "ConditionExpression": "attribute_not_exists(pk) OR #v=:v"
                    if row["revision"] == number(1)
                    else "#v=:v",
                    "ExpressionAttributeNames": {"#v": "version"},
                    "ExpressionAttributeValues": {":v": row["revision"]},
                }
            }
        )
    try:
        db.transact_write_items(TransactItems=writes)
    except db.exceptions.TransactionCanceledException as exc:
        if not any(
            r.get("Code") == "ConditionalCheckFailed"
            for r in exc.response.get("CancellationReasons", [])
        ):
            raise
        return None
    return updated


def current_job(db, table, identifier, *, reconcile=False):
    row = read(db, table, "JOB#" + identifier)
    if not row or int(row["expires"]["N"]) <= time.time():
        raise HTTPException(404, "Unknown job")
    if row["phase"]["S"] in ("queued", "running") and time.time() >= int(
        row["deadline"]["N"]
    ):
        return transition(db, table, row, "failed") or read(
            db, table, "JOB#" + identifier
        )
    # Coordinator polling can republish a lost stream delivery. Workers never
    # redispatch themselves. A token race with cancellation or claim must lose.
    if reconcile and row["phase"]["S"] in ("queued", "running"):
        now = int(time.time())
        due = max(int(row.get(k, number(0))["N"]) for k in ("dispatchAfter", "lease"))
        count = int(row.get("recoveries", number(0))["N"])
        if now >= due and count < 2 and int(row["attempt"]["N"]) < 3:
            row.update(dispatchAfter=number(now + 180), recoveries=number(count + 1))
            return transition(db, table, row, "queued") or read(
                db, table, "JOB#" + identifier
            )
    return row


def jobs(db, table, path, method, headers, role, subject, version):
    if role != "coordinator":
        raise HTTPException(403, "Coordinator required")
    parts = path.split("/")[4:]
    if not parts and method == "POST":
        identifier = str(uuid.UUID(headers["idempotency-key"]))
        expected = int(headers["if-match"])
        existing = read(db, table, "JOB#" + identifier)
        if not existing:
            if expected != version:
                raise HTTPException(409, "Refresh drill")
            write = insert_job(db, table, identifier, version)
            write["Put"]["Item"]["owner"] = {"S": subject}
            try:
                db.put_item(**write["Put"])
            except db.exceptions.ConditionalCheckFailedException:
                pass
        row = current_job(db, table, identifier)
        if row.get("owner") != {"S": subject} or row["revision"] != number(expected):
            raise HTTPException(409, "Operation reused")
    elif (len(parts) == 1 and method == "GET") or (
        len(parts) == 2 and parts[1] == "cancel" and method == "POST"
    ):
        identifier = str(uuid.UUID(parts[0]))
        row = current_job(db, table, identifier)
        if row.get("owner", {"S": subject}) != {"S": subject}:
            raise HTTPException(404, "Unknown job")
        if method == "GET":
            row = current_job(db, table, identifier, reconcile=True)
        if method == "POST" and row["phase"]["S"] in ("queued", "running"):
            if not transition(db, table, row, "cancelled"):
                raise HTTPException(409, "Job changed")
            row = current_job(db, table, identifier)
    else:
        raise HTTPException(404, "Unknown operation")
    result = reply(
        {
            "id": identifier,
            "status": row["phase"]["S"],
            "attempt": int(row["attempt"]["N"]),
        },
        int(row["revision"]["N"]),
    )
    result["request_id"] = identifier
    return result


def execute(db, table, identifier):
    row = current_job(db, table, identifier)
    phase = row["phase"]["S"]
    if phase not in ("queued", "running"):
        return True
    now = int(time.time())
    if phase == "running" and int(row["lease"]["N"]) > now:
        return False
    attempt = int(row["attempt"]["N"]) + 1
    if attempt > 3:
        transition(db, table, row, "failed")
        return True
    row.update(attempt=number(attempt), lease=number(now + 100))
    row = transition(db, table, row, "running")
    if not row:
        return False
    revision = int(row["revision"]["N"])
    state = read(db, table, "STATE")
    if (int(state["version"]["N"]) if state else 1) != revision:
        transition(db, table, row, "stale")
        return True
    try:
        body = restore(db, table, state)
        body.pop("pendingPlan", None)
        act(body, "coordinator", "plan", Action())
        if body["route"] and not body.get("paused") and not valid(body):
            raise ValueError("Invalid proposal")
        pointer = stage(db, table, body, revision + 1, state)
    except (HTTPException, ValueError) as exc:
        print(encoded({"job": identifier, "failure": type(exc).__name__}))
        transition(db, table, row, "failed")
        return True
    if time.time() >= int(row["deadline"]["N"]):
        transition(db, table, row, "failed")
    elif not transition(db, table, row, "succeeded", pointer):
        transition(db, table, row, "stale")
    return True


def consume(records, db, table):
    failed = []
    for record in records:
        try:
            item = queue_image(record)
            sk = item["sk"]["S"]
            if item["pk"] != key(sk)["pk"] or not sk.startswith("JOB#"):
                raise ValueError("Wrong drill")
            identifier = str(uuid.UUID(sk[4:]))
            completed = execute(db, table, identifier)
            print(
                json.dumps(
                    {
                        "event": "planner_delivery",
                        "job": identifier,
                        "acknowledged": completed,
                    }
                )
            )
            if completed:
                continue
        except (ClientError, HTTPException, KeyError, ValueError, TypeError) as exc:
            print(encoded({"failure": type(exc).__name__}))
        failed.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failed}


def position(db, table, state, version, role, method, headers, event):
    # TTL is a cleanup aid. Enforce visibility independently on every read.
    volunteers = ("volunteer", "backup")
    if method == "GET":
        if role != "coordinator":
            raise HTTPException(403, "Coordinator required")
        visible = {}
        for worker in volunteers:
            row = read(db, table, "FIX#" + worker)
            if row and "body" in row and row["revision"] == number(version):
                fix = json.loads(row["body"]["S"])
                if time.time() * 1000 - fix["observed"] < 30000:
                    visible[worker] = fix
        if state != read(db, table, "STATE"):
            raise HTTPException(409, "Assignment changed")
        return reply(visible, version)
    if role not in volunteers:
        raise HTTPException(403, "Volunteer only")
    slot = key("FIX#" + role)
    if method == "DELETE":
        # A tombstone blocks late arrival of an in-flight share, including clock skew.
        now = int(time.time())
        db.put_item(
            TableName=table,
            Item={
                **slot,
                "stamp": number((now + 2) * 1000),
                "expires": number(now + 35),
            },
        )
        return {"stopped": True}
    if method != "POST":
        raise HTTPException(405, "Invalid method")
    raw = event.get("body") or ""
    if len(raw) > 1024:
        raise HTTPException(413, "Oversized observation")
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw, validate=True)
    fix = CoarseFix.model_validate_json(raw)
    check_share(restore(db, table, state), role, version, int(headers["if-match"]), fix)
    item = {
        **slot,
        "body": {"S": encoded({**fix.model_dump(), "revision": version})},
        "revision": number(version),
        "stamp": number(fix.observed),
        "expires": number(fix.observed // 1000 + 31),
    }
    try:
        db.transact_write_items(
            TransactItems=[
                {
                    "ConditionCheck": {
                        "TableName": table,
                        "Key": key("STATE"),
                        "ConditionExpression": "#v=:v",
                        "ExpressionAttributeNames": {"#v": "version"},
                        "ExpressionAttributeValues": {":v": number(version)},
                    }
                },
                {
                    "Put": {
                        "TableName": table,
                        "Item": item,
                        "ConditionExpression": "attribute_not_exists(pk) OR #s < :s",
                        "ExpressionAttributeNames": {"#s": "stamp"},
                        "ExpressionAttributeValues": {":s": item["stamp"]},
                    }
                },
            ]
        )
    except db.exceptions.TransactionCanceledException as exc:
        if any(
            r.get("Code") == "ConditionalCheckFailed"
            for r in exc.response.get("CancellationReasons", [])
        ):
            raise HTTPException(409, "Assignment or observation changed") from exc
        raise
    return reply({"shared": True}, version)
