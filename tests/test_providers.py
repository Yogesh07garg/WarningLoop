import hmac
import json
from contextlib import closing

import pytest

from backend import main
from backend.providers import bind, redeem, verify


@pytest.mark.parametrize("provider", ["telegram", "whatsapp"])
def test_signed_reply(provider, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "db", str(tmp_path / "provider.db"))
    with closing(main.connect()) as c, c:
        with pytest.raises(ValueError):
            bind(c, provider, "17", 1)
        payload = bind(c, provider, "17", 1, True)
        secret = "local-test"
        if provider == "telegram":
            token = payload["reply_markup"]["inline_keyboard"][0][0]["callback_data"]
            raw = json.dumps(
                {
                    "callback_query": {
                        "message": {"chat": {"type": "private", "id": 17}},
                        "from": {"id": 17},
                        "data": token,
                    }
                }
            ).encode()
            sig = secret
        else:
            token = payload["interactive"]["action"]["buttons"][0]["reply"]["id"]
            msg = {"from": "17", "interactive": {"button_reply": {"id": token}}}
            raw = json.dumps(
                {"entry": [{"changes": [{"value": {"messages": [msg]}}]}]}
            ).encode()
            sig = "sha256=" + hmac.digest(secret.encode(), raw, "sha256").hex()
        with pytest.raises(ValueError):
            verify(provider, secret, "invalid", raw)
        receipt = verify(provider, secret, sig, raw)
        with pytest.raises(ValueError):
            redeem(c, type(receipt)(provider, "wrong", token))
        assert redeem(c, receipt) == "recorded"
        assert redeem(c, receipt) == "duplicate"
        v, s = c.execute("SELECT version,body FROM drill").fetchone()
        assert v == 2 and json.loads(s)["rows"][0]["ack"]
