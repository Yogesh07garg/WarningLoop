"""Mumbai only. No plaintext configuration fallback for hosted callbacks."""

import json
import os
import time
from threading import Lock

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

REGION = "ap-south-1"
PREFIX = "/warningloop-drill/"
NAMES = {"telegram-token", "telegram-webhook", "meta-access", "meta-app", "meta-verify"}


class Unavailable(RuntimeError):
    pass


class Parameters:
    def __init__(self, client=None):
        self.client = client
        self.cache: dict[str, tuple[float, int, str]] = {}
        self.lock = Lock()

    def invalidate(self, name):
        with self.lock:
            self.cache.pop(name, None)

    def get(self, name):
        if name not in NAMES or any(
            os.getenv(k, REGION) != REGION for k in ("AWS_DEFAULT_REGION", "AWS_REGION")
        ):
            raise Unavailable("Invalid parameter configuration")
        with self.lock:
            cached = self.cache.get(name)
            if cached and time.monotonic() < cached[0] and time.time() < cached[1]:
                return cached[2]
            self.cache.pop(name, None)
            try:
                if self.client is None:
                    self.client = boto3.client(
                        "ssm",
                        region_name=REGION,
                        config=Config(
                            connect_timeout=2,
                            read_timeout=3,
                            retries={"total_max_attempts": 2},
                            ignore_configured_endpoint_urls=True,
                        ),
                    )
                param = self.client.get_parameter(
                    Name=PREFIX + name, WithDecryption=True
                )["Parameter"]
                if param["Type"] != "SecureString" or param["Name"] != PREFIX + name:
                    raise ValueError
                data = json.loads(param["Value"])
                expiry = data["expires"]
                value = data["value"]
                if (
                    data["enabled"] is not True
                    or type(expiry) is not int
                    or expiry <= time.time()
                    or not isinstance(value, str)
                    or not value.strip()
                ):
                    raise ValueError
            except (KeyError, TypeError, ValueError, BotoCoreError, ClientError):
                raise Unavailable("Channel configuration unavailable") from None
            self.cache[name] = (time.monotonic() + 30, expiry, value)
            return value


parameters = Parameters()
