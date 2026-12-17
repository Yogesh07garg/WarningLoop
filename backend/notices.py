"""Local CAP rehearsal. Only opted-in synthetic subjects receive in-app copies."""

import json
import time

from .alerts import instant, lifecycle, targets


def reconcile(c, records, now):
    items = lifecycle(records, now)
    for item in items:
        if item["status"] != "Actual" or instant(item["sent"]) > now:
            continue
        if item["state"] in (
            "Unknown reference",
            "Revision under review",
            "Cancelled chain",
        ):
            c.execute(
                "UPDATE notices SET status='Under review' WHERE reference=? AND status='Active'",
                (json.dumps(item["key"]),),
            )
        for ref in item["refs"]:
            status = "Cancelled" if item["msgType"] == "Cancel" else "Superseded"
            c.execute(
                "UPDATE notices SET status=? WHERE reference=? AND status IN ('Active','Under review')",
                (status, json.dumps(ref)),
            )
    return items


def publish(c, records, digest, now):
    items = reconcile(c, records, now)
    item = next(
        (
            a
            for a in items
            if a["digest"] == digest
            and a.get("verified_sample") is True
            and a["state"] == "Within validity"
        ),
        None,
    )
    if not item:
        raise ValueError("Revision unavailable")
    body, epoch = c.execute(
        "SELECT body,revision FROM drill JOIN alert_epoch USING(id)"
    ).fetchone()
    recipients = {
        key
        for (key,) in c.execute(
            "SELECT subject FROM subscriptions WHERE epoch=?", (epoch,)
        )
    }
    count = 0
    for row in json.loads(body)["rows"]:
        if row["id"] not in recipients:
            continue
        matched = [
            v
            for v in item["info"]
            if targets(
                v,
                row.get("point"),
                {tuple(code) for code in row.get("verified_codes", [])},
            )
        ]
        if not matched:
            continue
        expiry = min(instant(v["expires"]).timestamp() for v in item["info"])
        detail = {
            "source": item["source"],
            "sent": item["sent"],
            "sender": item["sender"],
            "variants": [
                {
                    k: v[k]
                    for k in (
                        "event",
                        "language",
                        "headline",
                        "description",
                        "instruction",
                    )
                }
                for v in matched
            ],
        }
        count += c.execute(
            "INSERT OR IGNORE INTO notices(epoch,subject,digest,reference,detail,expires,status) VALUES(?,?,?,?,?,?,'Active')",
            (
                epoch,
                row["id"],
                digest,
                json.dumps(item["key"]),
                json.dumps(detail),
                expiry,
            ),
        ).rowcount
    return count


def history(c, subject, before):
    rows = c.execute(
        """SELECT seq,detail,expires,status FROM notices JOIN alert_epoch ON epoch=revision
    WHERE subject=? AND seq<? ORDER BY seq DESC LIMIT 21""",
        (subject, before),
    ).fetchall()
    return {
        "records": [
            dict(
                json.loads(detail),
                id=seq,
                expires=expires,
                status="Expired"
                if status == "Active" and expires <= time.time()
                else status,
            )
            for seq, detail, expires, status in rows[:20]
        ],
        "cursor": rows[19][0] if len(rows) > 20 else None,
        "subscribed": bool(
            c.execute(
                "SELECT 1 FROM subscriptions JOIN alert_epoch ON epoch=revision WHERE subject=?",
                (subject,),
            ).fetchone()
        ),
    }
