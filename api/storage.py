import json
import os
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import boto3
from dotenv import load_dotenv

load_dotenv()


def save_raw_event(payload: dict) -> dict:
    now = datetime.now(timezone.utc)
    dt_str = now.strftime("%Y-%m-%d")
    source = payload["source"].strip().lower().replace(" ", "_")
    event_id = f"evt_{uuid4().hex[:12]}"

    record = {
        "event_id": event_id,
        "ingested_at": now.isoformat(),
        "source": source,
        "category": payload.get("category", "general"),
        "title": payload["title"],
        "content": payload["content"],
        "metadata": payload.get("metadata", {}),
    }

    object_key = f"raw/source={source}/dt={dt_str}/{event_id}.json"
    body = json.dumps(record, indent=2)

    bucket = os.getenv("S3_BUCKET_NAME", "").strip()
    region = os.getenv("AWS_REGION", "ap-southeast-2").strip()

    if bucket:
        s3 = boto3.client(
            "s3",
            region_name=region,
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        )
        s3.put_object(
            Bucket=bucket,
            Key=object_key,
            Body=body.encode("utf-8"),
            ContentType="application/json",
        )
        return {"storage": "s3", "bucket": bucket, "key": object_key, "event_id": event_id}

    local_root = Path(os.getenv("LOCAL_LAKE_DIR", "local_lake"))
    target_path = local_root / object_key
    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_text(body, encoding="utf-8")
    return {"storage": "local", "path": str(target_path), "event_id": event_id}