"""Single-drill CAP projection. Only DynamoDB persists data between invocations."""

import base64
import json
import time
import uuid
import zlib
from contextlib import closing

from fastapi import HTTPException

from . import alerts, cloud, main
from .notices import history


def notices(db, table, state, version, role, path, method, event, headers):
    preview = path.endswith("/import")
    if method not in ("GET", "POST") or (preview and method != "POST"):
        raise HTTPException(405, "Invalid method")
    if preview and role != "coordinator" or method == "GET" and role != "household":
        raise HTTPException(403, "Role required")
    epoch = int((state or {}).get("epoch", cloud.number(1))["N"])
    item = cloud.read(db, table, "CHANNEL")
    snapshot = json.loads(zlib.decompress(item["payload"]["B"])) if item else {}
    if snapshot.get("epoch") != epoch or (
        item and int(item["expires"]["N"]) <= time.time()
    ):
        snapshot = {"epoch": epoch}
    # Hydrate only typed rows, never execute SQL supplied by storage.
    with closing(main.connect(":memory:")) as c, c:
        c.execute("UPDATE alert_epoch SET revision=?", (epoch,))
        c.executemany(
            "INSERT INTO subscriptions VALUES(?,?)", snapshot.get("subscriptions", [])
        )
        c.executemany(
            "INSERT INTO notices VALUES(?,?,?,?,?,?,?,?)", snapshot.get("records", [])
        )
        c.execute("DELETE FROM notices WHERE expires<unixepoch()-604800")
        if method == "GET":
            before = int(
                (event.get("queryStringParameters") or {}).get("before", 2**63 - 1)
            )
            if not 0 < before < 2**63:
                raise HTTPException(422, "Invalid cursor")
            if state != cloud.read(db, table, "STATE"):
                raise HTTPException(409, "Refresh drill")
            return main.reply(history(c, 0, before), version)
        c.execute(
            "UPDATE drill SET version=?,body=?",
            (version, json.dumps(cloud.restore(db, table, state))),
        )
        source = snapshot.setdefault("source", {"history": [], "cache": {}})
        if preview:
            result = main.apply_preview(c, alerts.refresh_snapshot(source))
        else:
            raw = event.get("body") or ""
            if len(raw) > 2048:
                raise HTTPException(413, "Oversized action")
            if event.get("isBase64Encoded"):
                raw = base64.b64decode(raw, validate=True)
            if source.get("attempt") and not source.get("stale", True):
                c.execute(
                    "INSERT INTO cap_snapshot VALUES(1,?,?)",
                    (source["attempt"], json.dumps(source["history"])),
                )
            action = main.NoticeAction.model_validate_json(raw)
            result = main.apply_notice(c, action, role, int(headers["if-match"]))
        snapshot["records"] = c.execute("SELECT * FROM notices").fetchall()
        snapshot["subscriptions"] = c.execute("SELECT * FROM subscriptions").fetchall()
    payload = zlib.compress(json.dumps(snapshot).encode())
    if len(payload) > 160000:
        raise HTTPException(413, "Channel snapshot too large. No changes saved")
    expires = cloud.number(int(time.time()) + 604800)
    update = {
        "TableName": table,
        "Item": {
            **cloud.key("CHANNEL"),
            "payload": {"B": payload},
            "token": {"S": str(uuid.uuid4())},
            "expires": expires,
        },
        "ConditionExpression": "attribute_not_exists(pk)",
    }
    if item:
        update.update(
            ConditionExpression="#t=:old",
            ExpressionAttributeNames={"#t": "token"},
            ExpressionAttributeValues={":old": item["token"]},
        )
    check = {
        "TableName": table,
        "Key": cloud.key("STATE"),
        "ConditionExpression": "attribute_not_exists(pk)",
    }
    if state:
        check.update(
            ConditionExpression="#v=:v",
            ExpressionAttributeNames={"#v": "version"},
            ExpressionAttributeValues={":v": cloud.number(version)},
        )
    audit = {
        **cloud.key("AUDIT#" + result["request_id"]),
        "version": cloud.number(version),
        "expires": expires,
        "action": {"S": "alerts/import" if preview else result["data"]["action"]},
    }
    try:
        db.transact_write_items(
            TransactItems=[
                {"ConditionCheck": check},
                {"Put": update},
                {
                    "Put": {
                        "TableName": table,
                        "Item": audit,
                        "ConditionExpression": "attribute_not_exists(pk)",
                    }
                },
            ]
        )
    except db.exceptions.TransactionCanceledException as exc:
        if any(
            reason.get("Code") == "ConditionalCheckFailed"
            for reason in exc.response.get("CancellationReasons", [])
        ):
            raise HTTPException(
                409, "Channel changed. Refresh before retrying"
            ) from exc
        raise
    return result
