import httpx
from fastapi.testclient import TestClient

from tests import sam_web


def test_backup_outage_recovery(monkeypatch, caplog):
    client = TestClient(sam_web.app, base_url=sam_web.origin)
    replies = iter([{"errorMessage": "private"}, [503, {}], [403, {}], [200, {}]])

    def post(*args, **kwargs):
        return httpx.Response(
            200, json=next(replies), request=httpx.Request("POST", args[0])
        )

    monkeypatch.setattr(httpx, "post", post)

    def login(role):
        return client.post("/api/v1/local/" + role, headers={"x-drill": "synthetic"})

    assert login("unknown").status_code == 403
    failure = login("backup")
    assert failure.status_code == 503
    assert failure.json()["trace"] in caplog.text and "private" not in caplog.text
    assert login("backup").status_code == 503
    assert login("backup").status_code == 403
    success = login("backup")
    assert success.json() == {"data": "backup"}
    assert success.headers["cache-control"] == "no-store"
