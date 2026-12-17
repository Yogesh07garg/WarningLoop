"""Consent-bound drill receipts. No network sends on application startup or test."""

import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class Receipt:
    provider: str
    recipient: str
    token: str


@dataclass(frozen=True)
class DeliveryStatus:
    recipient: str
    message_id: str
    status: str


def reconcile(c, event):
    row = c.execute(
        "SELECT id,state FROM outbox WHERE provider='whatsapp' AND recipient=? AND external=?",
        (digest(event.recipient), digest(event.message_id)),
    ).fetchone()
    if event.status in ("delivered", "read"):
        new = "DELIVERED"
    elif event.status == "failed":
        new = "FAILED"
    elif event.status == "sent":
        new = "SENT_TO_PROVIDER"
    else:
        raise ValueError("Unknown status")
    if not row:
        recipient = digest(event.recipient)
        c.execute("DELETE FROM pending_status WHERE expires<=unixepoch()")
        if not c.execute(
            "SELECT 1 FROM outbox WHERE provider='whatsapp' AND recipient=? AND state='SENDING'",
            (recipient,),
        ).fetchone():
            raise ValueError("Unrecognized delivery")
        c.execute(
            "INSERT OR IGNORE INTO pending_status VALUES(?,?,?,unixepoch()+300)",
            (recipient, digest(event.message_id), event.status),
        )
        return "pending"
    key, state = row
    if (
        state == new
        or state == "DELIVERED"
        or (state == "FAILED" and new == "SENT_TO_PROVIDER")
    ):
        return "duplicate"
    c.execute("UPDATE outbox SET state=? WHERE id=?", (new, key))
    return new


def message(provider, recipient, token):
    text = (
        "DRILL ONLY · Synthetic cold-wave exercise. Confirm receipt only. No dispatch."
    )
    if provider == "telegram":
        return {
            "chat_id": recipient,
            "text": text,
            "reply_markup": {
                "inline_keyboard": [
                    [{"text": "Confirm drill receipt", "callback_data": token}]
                ]
            },
        }
    if provider == "whatsapp":
        # Session message only, after the test recipient initiates a conversation.
        return {
            "messaging_product": "whatsapp",
            "to": recipient,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {"text": text},
                "action": {
                    "buttons": [
                        {
                            "type": "reply",
                            "reply": {"id": token, "title": "Confirm drill"},
                        }
                    ]
                },
            },
        }
    raise ValueError("Unsupported provider")


def verify(provider, secret, signature, raw):
    if not secret or not signature or len(raw) > 65536:
        raise ValueError("Missing authentication")
    expected = (
        secret
        if provider == "telegram"
        else "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
    )
    if not hmac.compare_digest(signature.encode(), expected.encode()):
        raise ValueError("Signature rejected")
    data = json.loads(raw)
    if provider == "telegram":
        q = data["callback_query"]
        if (
            q["message"]["chat"]["type"] != "private"
            or q["from"]["id"] != q["message"]["chat"]["id"]
        ):
            raise ValueError("Private reply required")
        return Receipt(provider, str(q["from"]["id"]), q["data"])
    if provider == "whatsapp":
        events: list[Receipt | DeliveryStatus] = []
        for entry in data["entry"]:
            for change in entry["changes"]:
                value = change["value"]
                for event in value.get("statuses", []):
                    events.append(
                        DeliveryStatus(
                            event["recipient_id"], event["id"], event["status"]
                        )
                    )
                for msg in value.get("messages", []):
                    button = msg.get("interactive", {}).get("button_reply")
                    if button:
                        events.append(Receipt(provider, msg["from"], button["id"]))
        if (
            not events
            or len(events) > 128
            or any(
                not isinstance(v, str) or not v
                for e in events
                for v in vars(e).values()
            )
        ):
            raise ValueError("Invalid batch")
        return events[0] if len(events) == 1 else events
    raise ValueError("Unknown provider")


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def bind(c, provider, recipient, version, consent=False, *, expires=None):
    if not consent or not recipient:
        raise ValueError("Recorded consent required")
    token = secrets.token_urlsafe(24)
    payload = message(provider, recipient, token)
    current, epoch = c.execute(
        "SELECT version,revision FROM drill JOIN alert_epoch USING(id)"
    ).fetchone()
    if version != current:
        raise ValueError("Stale version")
    for action in ("ack", "Blankets", "Welfare check"):
        code = token if action == "ack" else secrets.token_urlsafe(24)
        c.execute(
            "INSERT INTO bindings VALUES(?,?,?,?,?,0)",
            (
                digest(code),
                provider,
                digest(str(recipient)),
                epoch,
                min(int(time.time()) + 900, expires)
                if expires is not None
                else int(time.time()) + 900,
            ),
        )
        c.execute("INSERT INTO reply_actions VALUES(?,?)", (digest(code), action))
        if action != "ack":
            title = "Request " + action
            if provider == "telegram":
                payload["reply_markup"]["inline_keyboard"].append(
                    [{"text": title, "callback_data": code}]
                )
            else:
                if action == "Welfare check":
                    title = "Ask for check-in"
                payload["interactive"]["action"]["buttons"].append(
                    {"type": "reply", "reply": {"id": code, "title": title}}
                )
    return payload


def redeem(c, receipt, optimize=None):
    token = digest(receipt.token)
    row = c.execute(
        "SELECT version,expires,used FROM bindings WHERE token=? AND provider=? AND recipient=?",
        (token, receipt.provider, digest(receipt.recipient)),
    ).fetchone()
    if not row or row[1] < time.time():
        raise ValueError("Unknown or expired reply")
    if row[2]:
        return "duplicate"
    version, body = c.execute("SELECT version,body FROM drill WHERE id=1").fetchone()
    if row[0] != c.execute("SELECT revision FROM alert_epoch").fetchone()[0]:
        raise ValueError("Stale binding")
    state = json.loads(body)
    if state["clock"] >= 7200:
        raise ValueError("Drill expired")
    binding = c.execute(
        "SELECT action FROM reply_actions WHERE token=?", (token,)
    ).fetchone()
    if not binding:
        raise ValueError("Unscoped legacy reply")
    household = state["rows"][0]
    if binding[0] == "ack":
        household["ack"] = True
    elif binding[0] not in household["help"]:
        household["help"].append(binding[0])
    from .drill import plan

    state["approved"] = False
    if state["route"] or state.get("summary"):
        state["route"] = (optimize or plan)(state)
    c.execute(
        "UPDATE drill SET body=?,version=version+1 WHERE id=1 AND version=?",
        (json.dumps(state), version),
    )
    c.execute("UPDATE bindings SET used=1 WHERE token=?", (token,))
    return "recorded"
