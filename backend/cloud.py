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

from .drill import seed
from .main import Action, act, reply, scoped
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
        try:
            db.put_item(
                TableName=table,
                Item={**key(sk), "body": {"S": payload}},
                ConditionExpression="attribute_not_exists(pk)",
            )
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "ConditionalCheckFailedException":
                raise
            if read(db, table, sk)["body"]["S"] != payload:
                raise HTTPException(503, "Staged data mismatch") from exc
    pointer = encoded(manifest)
    if len(pointer) > 100_000:
        raise HTTPException(413, "Manifest exceeds staging limit")
    return {**key("STATE"), "version": {"N": str(version)}, "manifest": {"S": pointer}}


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


def dispatch(event, db, table):
    headers = {k.lower(): v for k, v in event["headers"].items()}
    role, subject = authenticate(headers.get("authorization", ""))
    path = event["rawPath"]
    method = event["requestContext"]["http"]["method"]
    state = read(db, table, "STATE")
    version = int(state["version"]["N"]) if state else 1
    body = restore(db, table, state)
    roads_enabled = bool(os.getenv("WARNINGLOOP_OSM")) and SOURCE.is_file()
    if path == "/api/v1/inbox" and method == "GET":
        if role == "coordinator":
            body["roadAsset"] = roads_enabled
        return scoped(body, role, version)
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
        if item["digest"]["S"] != signature:
            raise HTTPException(409, "Operation reused")
        return json.loads(item["result"]["S"])

    existing = read(db, table, op)
    if existing:
        return replay(existing)
    if version != expected:
        raise HTTPException(409, "Refresh drill")
    act(body, role, action, data)
    result = reply({"mode": "DRILL", "action": action}, version + 1)
    event_item = {
        **key(op),
        "digest": {"S": signature},
        "result": {"S": json.dumps(result)},
        "expires": {"N": str(int(time.time()) + 604800)},
    }
    record = stage(db, table, body, version + 1, state)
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


def batch(records, db, table):
    failed = []
    for record in records:
        try:
            event = json.loads(record["body"])
            row = event["dynamodb"]["NewImage"]
            result = json.loads(row["result"]["S"])
            correlation = str(uuid.UUID(result["request_id"]))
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
        except (KeyError, TypeError, ValueError):
            failed.append({"itemIdentifier": record["messageId"]})
    return {"batchItemFailures": failed}


def handler(event, context):
    table = os.environ["TABLE"]
    if any(
        os.getenv(key, "ap-south-1") != "ap-south-1"
        for key in ("AWS_REGION", "AWS_DEFAULT_REGION")
    ):
        raise RuntimeError("Mumbai required")
    db = boto3.client("dynamodb", region_name="ap-south-1")
    if "Records" in event:
        return batch(event["Records"], db, table)
    try:
        payload = dispatch(event, db, table)
        status = 200
    except HTTPException as exc:
        status, payload = exc.status_code, {"message": exc.detail}
    except (ValidationError, KeyError, ValueError, TypeError):
        status, payload = 422, {"message": "Invalid input or configuration"}
    except ClientError:
        status, payload = 503, {"message": "Storage unavailable"}
    print(
        json.dumps(
            {"event": "api", "status": status, "request_id": context.aws_request_id}
        )
    )
    return {
        "statusCode": status,
        "headers": {"content-type": "application/json", "cache-control": "no-store"},
        "body": json.dumps(payload),
    }
