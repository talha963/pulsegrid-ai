import os
from fastapi import FastAPI

app = FastAPI(title="PulseGrid AI", version="0.1.0")


@app.get("/healthz")
def healthz():
    return {"status": "ok", "chunk": 1}


@app.get("/v1/status")
def status():
    return {
        "service": "pulsegrid-ai",
        "environment": os.getenv("APP_ENV", "local"),
        "ready": True,
    }