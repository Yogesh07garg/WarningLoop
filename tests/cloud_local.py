"""Run only against disposable DynamoDB Local, no cloud credentials."""

import json
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

import boto3
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException

from backend import cloud


def run():
    db = boto3.client(
        "dynamodb",
        endpoint_url="http://127.0.0.1:18000",
        region_name="us-east-1",
        aws_access_key_id="local",
        aws_secret_access_key="local",
    )
    table = "drill" + uuid.uuid4().hex
    db.create_table(
        TableName=table,
        KeySchema=[
            {"AttributeName": "pk", "KeyType": "HASH"},
            {"AttributeName": "sk", "KeyType": "RANGE"},
        ],
        AttributeDefinitions=[
            {"AttributeName": k, "AttributeType": "S"} for k in ("pk", "sk")
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    os.environ.update(
        ISSUER="https://example.invalid",
        CLIENT_ID="fixture",
        SUBJECTS=json.dumps({"resident": "household"}),
    )
    cloud.verifier = lambda issuer: SimpleNamespace(
        get_signing_key_from_jwt=lambda token: SimpleNamespace(key=private.public_key())
    )
    now = int(time.time())
    claims = {
        "sub": "resident",
        "client_id": "fixture",
        "token_use": "access",
        "iat": now,
        "exp": now + 300,
        "iss": os.environ["ISSUER"],
    }

    def operation(i):
        headers = {
            "authorization": "Bearer " + jwt.encode(claims, private, algorithm="RS256"),
            "if-match": "1",
            "idempotency-key": str(uuid.uuid4()),
        }
        event = {
            "headers": headers,
            "body": "{}",
            "requestContext": {"http": {"method": "POST"}},
            "rawPath": "/api/v1/drills/current/ack",
        }
        try:
            return cloud.dispatch(event, db, table), event
        except HTTPException as e:
            assert e.status_code == 409
            return None

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(operation, range(20)))
    success = [r for r in results if r]
    assert len(success) == 1
    result, event = success[0]
    assert cloud.dispatch(event, db, table) == result
    items = db.scan(TableName=table)["Items"]
    assert len(items) == 2
    op = next(item for item in items if item["sk"]["S"].startswith("OP#"))
    good = {"messageId": "1", "body": json.dumps({"dynamodb": {"NewImage": op}})}
    bad = {"messageId": "2", "body": "invalid"}
    assert cloud.batch([good, good, bad], db, table) == {
        "batchItemFailures": [{"itemIdentifier": "2"}]
    }
    assert db.scan(TableName=table)["Count"] == 3
    print(
        "DynamoDB Local: 20 writes, one winner, replay stable, 1 audit after duplicate, malformed batch item isolated. Synthetic signed JWT and SQS envelope."
    )


if __name__ == "__main__":
    run()
