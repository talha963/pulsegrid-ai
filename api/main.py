import os
from typing import Any
from fastapi import FastAPI
from pydantic import BaseModel, Field
from api.storage import save_raw_event

app = FastAPI(title="PulseGrid AI", version="0.2.0")


class IngestRequest(BaseModel):
    source: str = Field(..., min_length=1, max_length=100)
    category: str = Field(default="general", max_length=100)
    title: str = Field(..., min_length=1, max_length=300)
    content: str = Field(..., min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


@app.get("/healthz")
def healthz():
    return {"status": "ok", "chunk": 2}


@app.get("/v1/status")
def status():
    return {
        "service": "pulsegrid-ai",
        "environment": os.getenv("APP_ENV", "local"),
        "s3_configured": bool(os.getenv("S3_BUCKET_NAME")),
        "ready": True,
    }


@app.post("/v1/ingest")
def ingest_event(item: IngestRequest):
    result = save_raw_event(item.model_dump())
    return {"status": "ingested", **result}