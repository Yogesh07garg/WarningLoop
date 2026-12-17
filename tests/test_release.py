from io import BytesIO
from types import SimpleNamespace

import pytest

from scripts.promote import promote
from scripts.rotate import write


def test_rotation():
    class Client:
        meta = SimpleNamespace(region_name="ap-south-1")

        def put_parameter(self, **kw):
            assert (
                kw["Tier"] == "Standard"
                and kw["KeyId"] == "alias/aws/ssm"
                and kw["Type"] == "SecureString"
            )
            return {"Version": 2}

    c = Client()
    assert write(c, "meta-verify", "", 0) == 2
    with pytest.raises(ValueError):
        write(c, "meta-app", "x" * 4096, 4000000000)
    with pytest.raises(ValueError):
        write(c, "unapproved", "x", 4000000000)


def test_rollback():
    class Client:
        meta = SimpleNamespace(region_name="ap-south-1")

        def __init__(self):
            self.images = {}

        def get_waiter(self, name):
            return SimpleNamespace(wait=lambda **kwargs: None)

        def get_function(self, FunctionName):
            return {
                "Configuration": {
                    "FunctionArn": "arn:aws:lambda:ap-south-1:123456789012:function:"
                    + FunctionName,
                    "LastUpdateStatus": "Successful",
                    "RevisionId": "a",
                },
                "Code": {"ResolvedImageUri": self.images.get(FunctionName, "old")},
            }

        def update_function_code(self, FunctionName, ImageUri, RevisionId):
            self.images[FunctionName] = ImageUri

        def invoke(self, **kwargs):
            return {"Payload": BytesIO(b'{"statusCode":200}')}

    c = Client()
    image = (
        "123456789012.dkr.ecr.ap-south-1.amazonaws.com/warningloop-drill@sha256:"
        + "a" * 64
    )
    with pytest.raises(ValueError):
        promote(c, image.replace("ap-south-1", "invalid"))
    with pytest.raises(RuntimeError, match="smoke failed"):
        promote(c, image)
    assert len(c.images) == 2 and set(c.images.values()) == {"old"}
