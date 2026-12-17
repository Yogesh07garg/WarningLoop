"""Operator-only recovery. Never send DLQ payloads directly to a live queue."""

import hashlib
import json
import time
import uuid

from . import cloud


def inspect_message(db, table, message, stream_arn):
    body = message["Body"]
    event = json.loads(body)
    if isinstance(event, list) and len(event) == 1:
        event = event[0]
    if (
        not isinstance(event, dict)
        or not stream_arn
        or event.get("eventSourceARN") != stream_arn
    ):
        raise ValueError("Unknown source")
    record = event["dynamodb"]
    image = record["NewImage"]
    sk = image["sk"]["S"]
    if record["Keys"] != cloud.key(sk) or image["pk"] != cloud.key(sk)["pk"]:
        raise ValueError("Wrong drill")
    row = cloud.read(db, table, sk)
    now = int(time.time())
    if not row or int(row["expires"]["N"]) <= now:
        raise ValueError("Gone or expired")
    if sk.startswith("OP#") and event["eventName"] == "INSERT" and image == row:
        kind = "audit"
        correlation = str(uuid.UUID(json.loads(row["result"]["S"])["request_id"]))
    elif sk.startswith("JOB#") and event["eventName"] in ("INSERT", "MODIFY"):
        kind = "planning"
        correlation = str(uuid.UUID(sk[4:]))
        if (
            image.get("phase") != {"S": "queued"}
            or image["revision"] != row["revision"]
        ):
            raise ValueError("Unexpected job event")
        state = cloud.read(db, table, "STATE") or {"version": cloud.number(1)}
        if (
            row["revision"] != state["version"]
            or row["phase"]["S"] != "queued"
            or int(row["deadline"]["N"]) <= now
        ):
            raise ValueError("Job no longer eligible")
        if (
            int(row["recoveries"]["N"]) >= 2
            or int(row["attempt"]["N"]) >= 3
            or int(row["dispatchAfter"]["N"]) > now
        ):
            raise ValueError("Recovery not due")
    else:
        raise ValueError("Unattributed envelope")
    # Bind review to both the delivery and current database version.
    token = hashlib.sha256(
        cloud.encoded([message["MessageId"], body, row]).encode()
    ).hexdigest()
    return {"kind": kind, "correlation": correlation, "review": token}, row


def replay(db, table, message, stream_arn, *, approved):
    review, row = inspect_message(db, table, message, stream_arn)
    if approved != review["review"]:
        raise ValueError("Review one current message first")
    if review["kind"] == "audit":
        result = cloud.batch(
            [
                {
                    "messageId": message["MessageId"],
                    "body": json.dumps({"dynamodb": {"NewImage": row}}),
                }
            ],
            db,
            table,
        )
        if result["batchItemFailures"]:
            raise RuntimeError("Audit not committed")
        saved = cloud.read(db, table, "AUDIT#" + review["correlation"])
        if not saved or saved["version"] != cloud.number(
            json.loads(row["result"]["S"])["version"]
        ):
            raise RuntimeError("Audit mismatch")
        return "audit confirmed"
    updated = cloud.current_job(db, table, review["correlation"], reconcile=True)
    if updated["phase"]["S"] != "queued" or updated["recoveries"] == row["recoveries"]:
        raise RuntimeError("Recovery raced or deferred")
    return "queued, verify completion separately"
