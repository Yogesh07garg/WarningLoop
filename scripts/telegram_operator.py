"""Private operator workstation only. Never called by a webhook or timer."""

import time
from getpass import getpass

import boto3
from botocore.config import Config

from backend.channel import operator_delivery
from backend.delivery import Destination
from backend.parameters import parameters


def send_one(db, revision, recipient, consent_end, *, approved=False, transport=None):
    now = int(time.time())
    if (
        not approved
        or not now < consent_end <= now + 900
        or not recipient.isascii()
        or not recipient.isdecimal()
    ):
        raise ValueError(
            "Confirm private drill recipient and consent for at most 15 minutes"
        )
    dest = Destination(
        "telegram", recipient, parameters.get("telegram-token"), consent_end
    )
    return operator_delivery(
        db, "warningloop-drill", dest, revision, authorized=True, transport=transport
    )


if __name__ == "__main__":
    revision = int(input("Reviewed synthetic drill revision: "))
    recipient = getpass("Consenting private chat ID (hidden): ")
    until = int(input("Consent expiry UTC epoch seconds: "))
    approved = (
        input("Type SEND ONE DRILL only with explicit participant approval: ")
        == "SEND ONE DRILL"
    )
    db = boto3.client(
        "dynamodb",
        region_name="ap-south-1",
        config=Config(ignore_configured_endpoint_urls=True),
    )
    print(send_one(db, revision, recipient, until, approved=approved))
