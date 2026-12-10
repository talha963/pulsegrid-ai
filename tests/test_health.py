from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)


def test_healthz():
    res = client.get("/healthz")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_status():
    res = client.get("/v1/status")
    assert res.status_code == 200
    assert res.json()["ready"] is True