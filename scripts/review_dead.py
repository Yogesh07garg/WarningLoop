"""Private one-message review. No automatic receive, delete or bulk redrive."""

import argparse
import json
from pathlib import Path

import boto3
from botocore.config import Config

from backend.redrive import inspect_message, replay


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("envelope", type=Path)
    parser.add_argument("--approve")
    args = parser.parse_args()
    message = json.loads(args.envelope.read_text(encoding="utf-8-sig"))["Messages"]
    if len(message) != 1:
        raise ValueError("Select one message")
    config = Config(
        ignore_configured_endpoint_urls=True, retries={"total_max_attempts": 2}
    )
    db = boto3.client("dynamodb", region_name="ap-south-1", config=config)
    table = "warningloop-drill"
    stream = db.describe_table(TableName=table)["Table"]["LatestStreamArn"]
    review, _ = inspect_message(db, table, message[0], stream)
    print(json.dumps(review))
    if args.approve:
        print(replay(db, table, message[0], stream, approved=args.approve))


if __name__ == "__main__":
    main()
