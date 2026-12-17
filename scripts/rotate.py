"""Separate operator-only rotation path. Never invoked by Terraform or CI."""

import getpass
import json
import sys
import time

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from backend.parameters import NAMES, PREFIX, REGION


def write(client, name, value, expiry):
    if name not in NAMES or client.meta.region_name != REGION:
        raise ValueError("Invalid parameter")
    if value and expiry <= time.time():
        raise ValueError("Expired")
    payload = json.dumps({"enabled": bool(value), "value": value, "expires": expiry})
    if len(payload.encode()) > 4096:
        raise ValueError("Exceeds Standard size")
    return client.put_parameter(
        Name=PREFIX + name,
        Value=payload,
        Type="SecureString",
        KeyId="alias/aws/ssm",
        Tier="Standard",
        Overwrite=True,
    )["Version"]


if __name__ == "__main__":
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise SystemExit("Private terminal required")
    name = input("Approved parameter suffix: ")
    if (
        name not in NAMES
        or input("With explicit approval type ROTATE or abort: ") != "ROTATE"
    ):
        raise SystemExit("No change")
    try:
        value = getpass.getpass("Credential (blank disables): ")
        expiry = (
            int(input("Provider expiry or earlier UTC epoch seconds: ")) if value else 0
        )
        client = boto3.client(
            "ssm",
            region_name=REGION,
            config=Config(ignore_configured_endpoint_urls=True),
        )
        print("Version", write(client, name, value, expiry))
    except (ValueError, ClientError, BotoCoreError):
        raise SystemExit(
            "Rotation unconfirmed. Check authorized parameter metadata privately."
        ) from None
