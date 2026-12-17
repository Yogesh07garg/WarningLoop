"""One-shot drill delivery. Explicit operator consent and a matching recipient required.
A process crash after claim is ambiguous. Never automatically resubmit that message.
"""

import json
import re
import time
from dataclasses import dataclass

import httpx

from .providers import DeliveryStatus, bind, digest, reconcile


@dataclass(frozen=True, repr=False)
class Destination:
    provider: str
    recipient: str
    credential: str
    consent_until: int
    phone_id: str = ""
    graph_version: str = ""
    session_until: int = 0

    def endpoint(self, now):
        if (
            self.consent_until <= now
            or not self.credential
            or not self.recipient.isdecimal()
        ):
            raise ValueError("Missing consent or configuration")
        if self.provider == "telegram" and re.fullmatch(
            r"[0-9]+:[A-Za-z0-9_-]+", self.credential
        ):
            return f"https://api.telegram.org/bot{self.credential}/sendMessage", {}
        if (
            self.provider == "whatsapp"
            and self.phone_id.isdecimal()
            and re.fullmatch(r"v[0-9]+\.0", self.graph_version)
            and self.session_until > now
        ):
            return (
                f"https://graph.facebook.com/{self.graph_version}/{self.phone_id}/messages",
                {"Authorization": "Bearer " + self.credential},
            )
        raise ValueError("Channel or session unavailable")


def enqueue(c, dest, expected, *, approved=False):
    now = int(time.time())
    if not approved:
        raise ValueError("Manual drill approval required")
    dest.endpoint(now)
    with c:
        c.execute("BEGIN IMMEDIATE")
        version, body = c.execute(
            "SELECT version,body FROM drill WHERE id=1"
        ).fetchone()
        if (
            version != expected
            or json.loads(body).get("scenario")
            or json.loads(body)["rows"][0]["ack"]
            or not json.loads(body)["rows"][0].get("consent", True)
        ):
            raise ValueError("Receipt no longer pending")
        expected_epoch = c.execute("SELECT revision FROM alert_epoch").fetchone()[0]
        recipient = digest(dest.recipient)
        key = digest(f"{dest.provider}/{recipient}/{expected_epoch}")
        c.execute(
            "INSERT OR IGNORE INTO outbox(id,provider,recipient,revision,expires,state) VALUES(?,?,?,?,?,'QUEUED')",
            (
                key,
                dest.provider,
                recipient,
                expected_epoch,
                min(now + 900, dest.consent_until),
            ),
        )
        return key


def claim(c, key, dest):
    now = int(time.time())
    dest.endpoint(now)
    with c:
        c.execute("BEGIN IMMEDIATE")
        row = c.execute(
            "SELECT revision,expires FROM outbox WHERE id=? AND provider=? AND recipient=? AND state='QUEUED'",
            (key, dest.provider, digest(dest.recipient)),
        ).fetchone()
        if not row:
            return None
        version = c.execute("SELECT version FROM drill WHERE id=1").fetchone()[0]
        if (
            c.execute("SELECT revision FROM alert_epoch").fetchone()[0] != row[0]
            or now >= row[1]
            or json.loads(c.execute("SELECT body FROM drill").fetchone()[0])["rows"][0][
                "ack"
            ]
        ):
            c.execute("UPDATE outbox SET state='EXPIRED' WHERE id=?", (key,))
            return None
        payload = bind(
            c, dest.provider, dest.recipient, version, consent=True, expires=row[1]
        )
        c.execute("UPDATE outbox SET state='SENDING',claimed=? WHERE id=?", (now, key))
        return payload


def recover(c, now):
    with c:
        return c.execute(
            "UPDATE outbox SET state='UNKNOWN' WHERE state='SENDING' AND claimed<=?",
            (now - 120,),
        ).rowcount


def deliver_once(c, key, dest, *, authorized=False, transport=None):
    if not authorized:
        raise ValueError("Outbound test authorization required")
    payload = claim(c, key, dest)
    if not payload:
        return "NOT_CLAIMED"

    def active():
        return c.execute(
            "SELECT 1 FROM outbox JOIN alert_epoch ON outbox.revision=alert_epoch.revision WHERE outbox.id=? AND state='SENDING' AND expires>unixepoch()",
            (key,),
        ).fetchone()

    status, external = transmit(dest, payload, active, transport)
    return finish(c, key, dest, status, external)


def transmit(dest, payload, active, transport):
    url, headers = dest.endpoint(time.time())
    status = "UNKNOWN"
    external = None
    try:
        with httpx.Client(
            timeout=10, transport=transport, follow_redirects=False, trust_env=False
        ) as client:
            # Only connect failures precede transmission. Never retry a read timeout.
            for attempt in range(3):
                dest.endpoint(time.time())
                if not active():
                    raise ValueError("Authorization expired")
                try:
                    response = client.post(url, json=payload, headers=headers)
                    break
                except (httpx.ConnectError, httpx.ConnectTimeout):
                    if attempt == 2:
                        raise
                    time.sleep(0.25 * 2**attempt)
        if 400 <= response.status_code < 500:
            status = "REJECTED"
        if response.is_success:
            data = response.json()
            if dest.provider == "telegram" and data.get("ok") is True:
                external = data["result"]["message_id"]
            elif dest.provider == "whatsapp":
                external = data["messages"][0]["id"]
            if external:
                status = "SENT_TO_PROVIDER"
    except (
        httpx.HTTPError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        AttributeError,
    ):
        # No logging of provider URLs, tokens, response content or identities.
        status = "UNKNOWN"
    return status, external


def finish(c, key, dest, status, external):
    with c:
        c.execute(
            "UPDATE outbox SET state=?,external=? WHERE id=? AND state='SENDING'",
            (status, digest(str(external)) if external else None, key),
        )
        if dest.provider == "whatsapp" and external and status == "SENT_TO_PROVIDER":
            pair = (digest(dest.recipient), digest(str(external)))
            c.execute("DELETE FROM pending_status WHERE expires<=unixepoch()")
            pending = c.execute(
                "SELECT status FROM pending_status WHERE recipient=? AND external=?",
                pair,
            ).fetchall()
            for (update,) in pending:
                reconcile(c, DeliveryStatus(dest.recipient, str(external), update))
            c.execute(
                "DELETE FROM pending_status WHERE recipient=? AND external=?", pair
            )
    return status
