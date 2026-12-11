import os
from typing import Any
from fastapi import FastAPI
from pydantic import BaseModel, Field
from api.elt import run_elt_pipeline
from api.storage import save_raw_event

app = FastAPI(title="PulseGrid AI", version="0.3.0")


class IngestRequest(BaseModel):
    source: str = Field(..., min_length=1, max_length=100)
    category: str = Field(default="general", max_length=100)
    title: str = Field(..., min_length=1, max_length=300)
    content: str = Field(..., min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class EltRunRequest(BaseModel):
    source: str | None = Field(default=None, max_length=100)
    dt: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    overwrite: bool = Field(default=False)


@app.get("/healthz")
def healthz():
    return {"status": "ok", "chunk": 3}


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


@app.post("/v1/elt/run")
def trigger_elt(req: EltRunRequest):
    result = run_elt_pipeline(source=req.source, dt=req.dt, overwrite=req.overwrite)
    return {"status": "completed", **result}