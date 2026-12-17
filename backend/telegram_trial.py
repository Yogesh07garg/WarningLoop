"""Interactive, dedicated synthetic bot only. No command-line credentials."""

import getpass
import os
import re
import secrets
import time
from contextlib import closing

import httpx

from .delivery import Destination, deliver_once, enqueue
from .main import connect
from .poll import poll


def identify(client, token, username, challenge):
    if (
        os.getenv("TELEGRAM_MODE") != "poll"
        or os.getenv("TELEGRAM_WEBHOOK_SECRET")
        or not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+", token)
    ):
        raise ValueError("Configuration")

    def call(method, **params):
        response = client.post(
            f"https://api.telegram.org/bot{token}/{method}", json=params
        )
        response.raise_for_status()
        data = response.json()
        if data["ok"] is not True:
            raise ValueError("Rejected")
        return data["result"]

    me = call("getMe")
    if (
        me["is_bot"] is not True
        or str(me["id"]) != token.split(":")[0]
        or me["username"].lower() != username.lower()
        or call("getWebhookInfo")["url"]
    ):
        raise ValueError("Wrong bot or active webhook")
    print("In your own private bot chat send /start", challenge)
    for _ in range(6):
        updates = call(
            "getUpdates", timeout=10, allowed_updates=["message", "callback_query"]
        )
        for update in updates:
            message = update.get("message", {})
            chat = message.get("chat", {})
            if (
                chat.get("type") == "private"
                and chat.get("id") == message.get("from", {}).get("id")
                and message.get("text") == "/start " + challenge
            ):
                return str(chat["id"])
        if updates:
            time.sleep(5)
    raise ValueError("Binding timed out")


def run():
    token = getpass.getpass("Dedicated Telegram token (hidden): ")
    username = input("Expected bot username without @: ").strip()
    with httpx.Client(timeout=18, trust_env=False, follow_redirects=False) as client:
        recipient = identify(client, token, username, secrets.token_hex(12))
    if (
        input(
            "Own private account, 15 min consent. Type SEND ONE DRILL to authorize one cold-wave exercise: "
        )
        != "SEND ONE DRILL"
    ):
        return
    with closing(connect()) as c:
        version = c.execute("SELECT version FROM drill WHERE id=1").fetchone()[0]
        dest = Destination("telegram", recipient, token, int(time.time()) + 900)
        key = enqueue(c, dest, version, approved=True)
        state = deliver_once(c, key, dest, authorized=True)
        print(state)
        if state == "SENT_TO_PROVIDER":
            while time.time() < dest.consent_until:
                print(poll(c, token), flush=True)


if __name__ == "__main__":
    try:
        run()
    except KeyboardInterrupt:
        print("Stopped")
    except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError):
        raise SystemExit(
            "Check bot identity, poll mode, pending receipt and private binding. Inspect outbox before any further attempt."
        ) from None
