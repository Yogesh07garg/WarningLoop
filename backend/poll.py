"""Explicit local inbound-only poll, dedicated synthetic bot only."""

import os
import re
from contextlib import closing

import httpx

from .main import connect
from .providers import Receipt, digest, redeem


def poll(c, token, *, transport=None):
    if (
        os.getenv("TELEGRAM_MODE") != "poll"
        or os.getenv("TELEGRAM_WEBHOOK_SECRET")
        or not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token)
    ):
        raise ValueError("Dedicated polling configuration required")
    bot = digest(token.split(":")[0])
    with httpx.Client(
        transport=transport, timeout=20, trust_env=False, follow_redirects=False
    ) as client:

        def call(method, body):
            response = client.post(
                f"https://api.telegram.org/bot{token}/{method}", json=body
            )
            if not response.is_success:
                raise ValueError("Provider unavailable")
            payload = response.json()
            if payload["ok"] is not True:
                raise ValueError("Provider rejected request")
            return payload["result"]

        if call("getWebhookInfo", {})["url"] != "":
            raise ValueError("Webhook active")
        c.execute(
            "CREATE TABLE IF NOT EXISTS poll_cursor(bot TEXT PRIMARY KEY,offset INTEGER)"
        )
        row = c.execute("SELECT offset FROM poll_cursor WHERE bot=?", (bot,)).fetchone()
        updates = call(
            "getUpdates",
            {
                "timeout": 10,
                "limit": 20,
                "offset": row[0] if row else 0,
                "allowed_updates": ["callback_query"],
            },
        )
    counts = {"recorded": 0, "duplicate": 0, "ignored": 0}
    with c:
        c.execute("BEGIN IMMEDIATE")
        for update in updates:
            q = update.get("callback_query", {})
            chat = q.get("message", {}).get("chat", {})
            outcome = "ignored"
            if (
                chat.get("type") == "private"
                and isinstance(chat.get("id"), int)
                and chat["id"] == q.get("from", {}).get("id")
                and isinstance(q.get("data"), str)
            ):
                c.execute("SAVEPOINT reply")
                try:
                    outcome = redeem(c, Receipt("telegram", str(chat["id"]), q["data"]))
                except ValueError as exc:
                    c.execute("ROLLBACK TO reply")
                    if str(exc) not in {
                        "Unknown or expired reply",
                        "Stale binding",
                        "Drill expired",
                        "Unscoped legacy reply",
                    }:
                        raise
                c.execute("RELEASE reply")
            counts[outcome] += 1
            c.execute(
                "INSERT INTO poll_cursor VALUES(?,?) ON CONFLICT(bot) DO UPDATE SET offset=max(offset,excluded.offset)",
                (bot, update["update_id"] + 1),
            )
    return counts


if __name__ == "__main__":
    try:
        with closing(connect()) as connection:
            print(poll(connection, os.getenv("TELEGRAM_BOT_TOKEN", "")))
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError):
        raise SystemExit(
            "Poll failed. Check dedicated bot mode, webhook status and credentials locally."
        ) from None
