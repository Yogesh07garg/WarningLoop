"""Single-drill CAP projection. Only DynamoDB persists data between invocations."""

import base64
import json
import os
import time
import uuid
import zlib
from contextlib import closing

from fastapi import HTTPException

from . import alerts, cloud, main
from .notices import history

# Only digest-bound rows survive the request. Never store raw provider bodies.
TABLES = {"bindings": 6, "reply_actions": 2, "outbox": 8, "pending_status": 4}


def webhook(db, table, path, method, event, headers):
    from .providers import verify

    if os.getenv("CALLBACK_CONFIG") != "ssm":
        raise HTTPException(503, "Channel disabled")
    provider = path.rsplit("/", 1)[1]
    telegram = provider == "telegram"
    if method == "GET" and not telegram:
        return main.verify_challenge(event.get("queryStringParameters") or {})
    if method != "POST":
        raise HTTPException(405, "Invalid method")
    raw = event.get("body") or ""
    if len(raw) > 90000:
        raise HTTPException(413, "Payload limit")
    raw = (
        base64.b64decode(raw, validate=True)
        if event.get("isBase64Encoded")
        else raw.encode()
    )
    signature = headers.get(
        "x-telegram-bot-api-secret-token" if telegram else "x-hub-signature-256"
    )
    if not signature:
        raise HTTPException(403, "Missing signature")
    secret = main.callback_secret("telegram-webhook" if telegram else "meta-app", "")
    try:
        receipt = verify(provider, secret, signature, raw)
    except (ValueError, KeyError, TypeError, IndexError, AttributeError) as exc:
        raise HTTPException(403, "Invalid reply") from exc
    state = cloud.read(db, table, "STATE")
    version = int(state["version"]["N"]) if state else 1
    return transact(
        db, table, state, version, provider, path, method, event, headers, receipt
    )["data"]


def notices(db, table, state, version, role, path, method, event, headers):
    allowed: tuple[str, ...]
    if path.endswith("/subject"):
        if role != "household" or (
            method == "DELETE" and headers.get("x-confirm") != "erase"
        ):
            raise HTTPException(403, "Household confirmation required")
        allowed = ("GET", "DELETE")
    elif path.endswith("/import"):
        if role != "coordinator":
            raise HTTPException(403, "Coordinator required")
        allowed = ("POST",)
    else:
        if method == "GET" and role != "household":
            raise HTTPException(403, "Household only")
        allowed = ("GET", "POST")
    if method not in allowed:
        raise HTTPException(405, "Invalid method")
    return transact(db, table, state, version, role, path, method, event, headers)


def transact(
    db,
    table,
    state,
    version,
    role,
    path,
    method,
    event,
    headers,
    receipt=None,
    operation=None,
):
    preview = path.endswith("/import")
    subject = path.endswith("/subject")
    pointer = None
    job_write = None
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
        for name, width in TABLES.items():
            placeholders = ",".join(["?"] * width)
            c.executemany(
                f"INSERT INTO {name} VALUES({placeholders})", snapshot.get(name, [])
            )
        # An interrupted outbound claim cannot safely be retried.
        c.execute(
            "UPDATE outbox SET state='UNKNOWN' WHERE state='SENDING' AND claimed<=unixepoch()-120"
        )
        c.execute("DELETE FROM bindings WHERE expires<=unixepoch()")
        c.execute("DELETE FROM pending_status WHERE expires<=unixepoch()")
        c.execute(
            "DELETE FROM outbox WHERE expires<unixepoch()-604800 AND state!='SENDING'"
        )
        if method == "GET" and subject:
            result = main.response_export(c, version, cloud.restore(db, table, state))
            if state != cloud.read(db, table, "STATE"):
                raise HTTPException(409, "Refresh drill")
            return result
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
        if operation is not None:
            c.commit()
            result = main.reply({"action": operation(c)}, version)
        elif method == "DELETE":
            body = json.loads(c.execute("SELECT body FROM drill").fetchone()[0])
            main.clear_subject(c, body, version, int(headers["if-match"]))
            # Erasure cannot depend on remaining planner capacity. Keep other
            # frozen legs for a reviewed replan, never publish them as approved.
            body.pop("pendingPlan", None)
            body["paused"] = True
            pointer = cloud.stage(db, table, body, version + 1, state)
            pointer.pop("rollback", None)  # Erasure must survive rollback.
            pointer["epoch"] = cloud.number(version + 1)
            snapshot = {"epoch": version + 1}
            result = main.reply(
                {
                    "action": "subject/erase",
                    "erased": True,
                    "scope": "active drill only",
                },
                version + 1,
            )
        elif receipt is not None:
            outcome = main.apply_callbacks(c, receipt, lambda body: body["route"])
            next_version, encoded_body = c.execute(
                "SELECT version,body FROM drill"
            ).fetchone()
            if next_version != version:
                body = json.loads(encoded_body)
                if body["route"] or body.get("summary") or body.get("pendingPlan"):
                    body["pendingPlan"], job_write = cloud.replan_write(
                        db, table, body.get("pendingPlan"), next_version
                    )
                pointer = cloud.stage(db, table, body, next_version, state)
            result = main.reply({**outcome, "action": "callback/" + role}, next_version)
        elif preview:
            cloud.admit(db, table, "preview", 100)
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
                    (source["attempt"], json.dumps(alerts.activation_records(source))),
                )
            action = main.NoticeAction.model_validate_json(raw)
            result = main.apply_notice(c, action, role, int(headers["if-match"]))
        for name in TABLES:
            snapshot[name] = c.execute(f"SELECT * FROM {name}").fetchall()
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
    mutation = {"ConditionCheck": check}
    if pointer:
        check.pop("Key")
        mutation = {"Put": {**check, "Item": pointer}}
    audit = {
        **cloud.key("AUDIT#" + result["request_id"]),
        "version": cloud.number(result["version"]),
        "expires": expires,
        "action": {"S": "alerts/import" if preview else result["data"]["action"]},
    }
    try:
        db.transact_write_items(
            TransactItems=[
                mutation,
                *([job_write] if job_write else []),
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


def operator_delivery(db, table, dest, expected, *, authorized=False, transport=None):
    # Private operator entry only. Provider URLs and credentials never enter the API.
    from . import delivery

    if not authorized:
        raise ValueError("One private drill must be authorized")
    state = cloud.read(db, table, "STATE")
    if not state or int(state["version"]["N"]) != expected:
        raise HTTPException(409, "Refresh the drill")
    claim: dict[str, str | dict] = {}

    def prepare(c):
        delivery.recover(c, int(time.time()))
        key = delivery.enqueue(c, dest, expected, approved=True)
        payload = delivery.claim(c, key, dest)
        if payload:
            claim.update(key=key, payload=payload)
        return "delivery/claim" if payload else "delivery/skipped"

    def persist(current, operation):
        transact(
            db,
            table,
            current,
            int(current["version"]["N"]),
            "operator",
            "delivery",
            "POST",
            {},
            {},
            operation=operation,
        )

    cloud.admit(db, table, "outbound", 12)
    persist(state, prepare)
    if not claim:
        return "NOT_CLAIMED"

    def active():
        if cloud.read(db, table, "STATE") != state:
            return False
        item = cloud.read(db, table, "CHANNEL")
        if not item or int(item["expires"]["N"]) <= time.time():
            return False
        snapshot = json.loads(zlib.decompress(item["payload"]["B"]))
        return any(
            row[0] == claim["key"] and row[5] == "SENDING" and row[4] > time.time()
            for row in snapshot["outbox"]
        )

    status, external = delivery.transmit(dest, claim["payload"], active, transport)

    def complete(c):
        if not c.execute(
            "SELECT 1 FROM outbox WHERE id=? AND state='SENDING'", (claim["key"],)
        ).fetchone():
            raise HTTPException(409, "Claim changed")
        delivery.finish(c, claim["key"], dest, status, external)
        return "delivery/" + status

    # Only reconcile storage on a race. Never repeat the provider request.
    for _ in range(3):
        current = cloud.read(db, table, "STATE")
        if not current or current.get("epoch") != state.get("epoch"):
            return "UNKNOWN"
        try:
            persist(current, complete)
            return status
        except HTTPException as exc:
            if exc.status_code != 409:
                raise
    return "UNKNOWN"
