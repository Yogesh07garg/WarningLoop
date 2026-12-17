"""Read-only check of the single December Telegram trial before retention cleanup."""

import json
import sqlite3
from contextlib import closing

from backend.drill import seed


def verify():
    with closing(sqlite3.connect("file:warning.db?mode=ro", uri=True)) as db:
        db.execute("BEGIN")
        rows = db.execute("""
            SELECT r.action FROM outbox o
            JOIN bindings b ON b.provider=o.provider AND b.recipient=o.recipient
                AND b.version=o.revision AND b.expires=o.expires
            JOIN reply_actions r ON b.token=r.token
            JOIN alert_epoch a ON a.revision=b.version
            WHERE o.provider='telegram' AND o.state='SENT_TO_PROVIDER'
              AND length(o.external)=64 AND length(o.recipient)=64
              AND length(b.token)=64 AND b.used=1 AND o.expires-o.claimed=900
              AND a.revision=1 ORDER BY r.action
        """).fetchall()
        if rows != [("Blankets",), ("Welfare check",), ("ack",)]:
            raise ValueError("Trial correlation unavailable")
        for table, count in (("outbox", 1), ("bindings", 3), ("operations", 0)):
            if db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] != count:
                raise ValueError("Unexpected record count")
        version, body = db.execute(
            "SELECT version,body FROM drill WHERE id=1"
        ).fetchone()
        expected = seed()
        expected["rows"][0].update(ack=True, help=["Blankets", "Welfare check"])
        if version != 4 or json.loads(body) != expected:
            raise ValueError("Unexpected state")
        print("One Telegram acceptance, 900s window, matching recipient and epoch.")
        print("Three consumed actions: Blankets, Welfare check, ack. Revision 4.")
        print(
            "Full drill matches seed plus those changes. Pending contact, no fulfillment."
        )


if __name__ == "__main__":
    verify()
