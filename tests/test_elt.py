import json
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)


def test_elt_local_transform_and_idempotency(tmp_path, monkeypatch):
    monkeypatch.delenv("S3_BUCKET_NAME", raising=False)
    monkeypatch.setenv("LOCAL_LAKE_DIR", str(tmp_path))

    ingest_payload = {
        "source": "News Feed",
        "category": "AI Infra",
        "title": "  Edge Nodes Expand  ",
        "content": "  Models run closer to users for lower latency.  ",
        "metadata": {"region": "apac"},
    }
    ingest_res = client.post("/v1/ingest", json=ingest_payload)
    assert ingest_res.status_code == 200

    first_run = client.post("/v1/elt/run", json={})
    assert first_run.status_code == 200
    first_data = first_run.json()
    assert first_data["storage"] == "local"
    assert first_data["processed_count"] == 1
    assert first_data["skipped_count"] == 0
    assert len(first_data["curated_keys"]) == 1

    curated_rel = first_data["curated_keys"][0]
    assert curated_rel.startswith("curated/source=news_feed/dt=")

    curated_file = tmp_path / curated_rel
    curated_record = json.loads(curated_file.read_text(encoding="utf-8"))
    assert curated_record["source"] == "news_feed"
    assert curated_record["category"] == "ai_infra"
    assert curated_record["title"] == "Edge Nodes Expand"
    assert curated_record["content"] == "Models run closer to users for lower latency."
    assert curated_record["word_count"] == 8
    assert curated_record["char_count"] == len("Models run closer to users for lower latency.")
    assert "processed_at" in curated_record

    second_run = client.post("/v1/elt/run", json={})
    assert second_run.status_code == 200
    second_data = second_run.json()
    assert second_data["processed_count"] == 0
    assert second_data["skipped_count"] == 1