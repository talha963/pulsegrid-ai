from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)


def test_ingest_local_fallback(tmp_path, monkeypatch):
    monkeypatch.delenv("S3_BUCKET_NAME", raising=False)
    monkeypatch.setenv("LOCAL_LAKE_DIR", str(tmp_path))

    payload = {
        "source": "news_feed",
        "category": "tech",
        "title": "AI Chips Demand Rises",
        "content": "Data center demand continues to climb.",
        "metadata": {"region": "global"},
    }
    res = client.post("/v1/ingest", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ingested"
    assert data["storage"] == "local"
    normalized_path = data["path"].replace("\\", "/")
    assert "raw/source=news_feed/dt=" in normalized_path