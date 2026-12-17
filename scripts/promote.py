"""Protected CI only. Promote an already reviewed Mumbai image digest."""

import os
import re

import boto3
from botocore.exceptions import BotoCoreError, ClientError

REGION = "ap-south-1"


def promote(client, image):
    if client.meta.region_name != REGION or not re.fullmatch(
        r"[0-9]{12}[.]dkr[.]ecr[.]ap-south-1[.]amazonaws[.]com/warningloop-drill@sha256:[0-9a-f]{64}",
        image,
    ):
        raise ValueError("Expected immutable Mumbai digest")
    changed = []
    waiter = client.get_waiter("function_updated_v2")

    def inspect(name):
        data = client.get_function(FunctionName=name)
        config = data["Configuration"]
        if (
            config["FunctionArn"].split(":")[4] != image.split(".")[0]
            or config["LastUpdateStatus"] != "Successful"
        ):
            raise RuntimeError("Unready or wrong account")
        return data["Code"]["ResolvedImageUri"], config["RevisionId"]

    try:
        for name in (
            "warningloop-drill-planner",
            "warningloop-drill-worker",
            "warningloop-drill-maintenance",
            "warningloop-drill-api",
        ):
            old, revision = inspect(name)
            if old == image:
                continue
            client.update_function_code(
                FunctionName=name, ImageUri=image, RevisionId=revision
            )
            changed.append((name, old))
            waiter.wait(FunctionName=name)
            if inspect(name)[0] != image:
                raise RuntimeError("Image mismatch")
        result = client.invoke(
            FunctionName="warningloop-drill-api",
            Payload=b'{"headers":{},"rawPath":"/api/v1/inbox","requestContext":{"http":{"method":"GET"}}}',
        )
        import json

        if (
            result.get("FunctionError")
            or json.load(result["Payload"]).get("statusCode") != 401
        ):
            raise RuntimeError("Authentication smoke failed")
    except Exception:
        failures = []
        for name, old in reversed(changed):
            try:
                data = client.get_function(FunctionName=name)
                if data["Code"]["ResolvedImageUri"] == old:
                    continue
                if data["Code"]["ResolvedImageUri"] != image:
                    raise RuntimeError("Concurrent deployment")
                client.update_function_code(
                    FunctionName=name,
                    ImageUri=old,
                    RevisionId=data["Configuration"]["RevisionId"],
                )
                waiter.wait(FunctionName=name)
                if inspect(name)[0] != old:
                    raise RuntimeError("Rollback mismatch")
            except (
                BotoCoreError,
                ClientError,
                RuntimeError,
                KeyError,
                ValueError,
            ) as exc:
                failures.append((name, type(exc).__name__))
        if failures:
            raise RuntimeError("Manual rollback required", failures) from None
        raise


if __name__ == "__main__":
    if (
        os.environ.get("GITHUB_REF") != "refs/heads/main"
        or os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch"
    ):
        raise SystemExit("Protected manual workflow required")
    promote(boto3.client("lambda", region_name=REGION), os.environ["APPROVED_IMAGE"])
