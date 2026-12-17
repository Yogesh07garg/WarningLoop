import json

import pytest

from backend.parameters import Parameters, Unavailable


def test_ssm(monkeypatch):
    class Client:
        calls = 0
        enabled = True

        def get_parameter(self, Name, WithDecryption):
            assert Name == "/warningloop-drill/meta-app" and WithDecryption
            self.calls += 1
            return {
                "Parameter": {
                    "Name": Name,
                    "Type": "SecureString",
                    "Value": json.dumps(
                        {"enabled": self.enabled, "value": "fixture", "expires": 150}
                    ),
                }
            }

    client = Client()
    store = Parameters(client)
    monkeypatch.setattr("backend.parameters.time.time", lambda: 100)
    monkeypatch.setattr("backend.parameters.time.monotonic", lambda: 1)
    assert store.get("meta-app") == store.get("meta-app") == "fixture"
    assert client.calls == 1
    monkeypatch.setattr("backend.parameters.time.monotonic", lambda: 32)
    client.enabled = False
    with pytest.raises(Unavailable):
        store.get("meta-app")
    client.enabled = True
    assert store.get("meta-app") == "fixture"
    monkeypatch.setattr("backend.parameters.time.time", lambda: 150)
    with pytest.raises(Unavailable):
        store.get("meta-app")
    with pytest.raises(Unavailable):
        store.get("../other")
    monkeypatch.setenv("AWS_REGION", "invalid")
    with pytest.raises(Unavailable):
        store.get("meta-app")


def test_ssm_challenge(monkeypatch):
    from fastapi.testclient import TestClient

    from backend.main import app
    from backend.parameters import parameters

    monkeypatch.setenv("CALLBACK_CONFIG", "ssm")
    monkeypatch.setenv("WHATSAPP_VERIFY_TOKEN", "wrong")
    monkeypatch.setattr(
        parameters, "get", lambda name: "fixture" if name == "meta-verify" else None
    )
    c = TestClient(app)
    path = "/api/v1/webhooks/whatsapp?hub.mode=subscribe&hub.challenge=123&hub.verify_token="
    assert c.get(path + "wrong").status_code == 403
    assert c.get(path + "fixture").text == "123"
