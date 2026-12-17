import json
import time
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from backend import main
from backend.delivery import Destination, enqueue
from backend.scenarios import SCENARIOS
from tests.test_drill import login, post


@pytest.mark.parametrize("hazard", SCENARIOS)
def test_replay(hazard, tmp_path, monkeypatch):
    monkeypatch.setattr(main, "db", str(tmp_path / "replay.db"))
    monkeypatch.setenv("LOCAL_DRILL", "1")
    c = TestClient(main.app)
    coordinator = login(c, "coordinator")
    household = login(c, "household")

    def inbox(actor):
        return c.get("/api/v1/inbox", headers=actor).json()

    runs = []
    for _ in range(2):
        version = inbox(coordinator)["version"]
        assert post(
            c, coordinator, "reset", version, reviewed=True, number=91, category=hazard
        ).is_success
        first = inbox(coordinator)["data"]
        assert len(first["rows"]) == 500 and first["timeline"] == []
        assert first["scenario"] == inbox(household)["data"]["scenario"] == hazard
        assert first["clock"] == 0 and not first["approved"]
        with closing(main.connect()) as db:
            with pytest.raises(ValueError):
                enqueue(
                    db,
                    Destination("telegram", "17", "1:fixture", int(time.time()) + 300),
                    version + 1,
                    approved=True,
                )
            assert not db.execute("SELECT * FROM outbox").fetchall()
        sequence = []
        for step in range(1, 7):
            assert post(c, coordinator, "advance", version + step).is_success
            data = inbox(coordinator)["data"]
            assert data["clock"] == step * 300 and len(data["timeline"]) == step
            assert data["closed"] == (2 <= step < 5)
            assert data["backup"]["available"] == (step < 3 or step == 6)
            assert not data["rows"][0]["ack"]
            sequence.append(
                (sum(r["ack"] for r in data["rows"]), json.dumps(data["timeline"]))
            )
        assert sequence[0][0] == sequence[1][0] == sequence[2][0] < sequence[3][0]
        assert sequence[-1][0] == 400
        runs.append(sequence)
    assert runs[0] == runs[1]
