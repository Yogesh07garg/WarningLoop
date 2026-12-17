from uuid import uuid4

from fastapi.testclient import TestClient

from backend import main
from tests.test_drill import login, post


def test_private_retry(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(main, "db", str(tmp_path / "isolated.db"))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LOCAL_DRILL", "1")
    from scripts.phone_trial import create

    client = TestClient(create())
    h = login(client, "household")
    key = str(uuid4())
    assert post(client, h, "help", 1, key, category="Blankets").status_code == 503
    assert post(client, h, "help", 1, key, category="Blankets").json()["version"] == 2
    assert post(client, h, "ack", 2).json()["version"] == 3
    row = client.get("/api/v1/inbox", headers=h).json()["data"]["rows"][0]
    assert row["ack"] and row["help"] == ["Blankets"]
    log = capsys.readouterr().out
    assert key not in log and "same key" in log
