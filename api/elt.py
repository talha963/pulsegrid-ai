import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv

load_dotenv()


def _normalize_slug(value: str, default: str = "general") -> str:
    cleaned = "_".join(value.strip().lower().split())
    return cleaned or default


def _clean_text(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.strip().split())


def transform_raw_record(raw: dict[str, Any]) -> dict[str, Any]:
    source = _normalize_slug(str(raw.get("source", "unknown")), default="unknown")
    category = _normalize_slug(str(raw.get("category", "general")), default="general")
    title = _clean_text(raw.get("title", ""))
    content = _clean_text(raw.get("content", ""))
    words = [w for w in content.split(" ") if w]

    return {
        "event_id": raw["event_id"],
        "ingested_at": raw.get("ingested_at"),
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "category": category,
        "title": title,
        "content": content,
        "word_count": len(words),
        "char_count": len(content),
        "metadata": raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {},
    }


def _raw_to_curated_key(raw_key: str) -> str:
    normalized = raw_key.replace("\\", "/").lstrip("/")
    if normalized.startswith("raw/"):
        return "curated/" + normalized[4:]
    return f"curated/{normalized}"


def _build_raw_prefix(source: str | None, dt: str | None) -> str:
    prefix = "raw/"
    if source:
        prefix += f"source={_normalize_slug(source)}/"
        if dt:
            prefix += f"dt={dt.strip()}/"
    elif dt:
        prefix += ""
    return prefix


def _matches_filters(key: str, source: str | None, dt: str | None) -> bool:
    parts = key.replace("\\", "/").split("/")
    key_source = None
    key_dt = None
    for part in parts:
        if part.startswith("source="):
            key_source = part.split("=", 1)[1]
        elif part.startswith("dt="):
            key_dt = part.split("=", 1)[1]

    if source and key_source != _normalize_slug(source):
        return False
    if dt and key_dt != dt.strip():
        return False
    return key.endswith(".json")


def _run_local_elt(
    local_root: Path,
    source: str | None,
    dt: str | None,
    overwrite: bool,
) -> dict[str, Any]:
    raw_root = local_root / "raw"
    processed = 0
    skipped = 0
    curated_keys: list[str] = []

    if not raw_root.exists():
        return {
            "storage": "local",
            "processed_count": 0,
            "skipped_count": 0,
            "curated_keys": [],
        }

    for file_path in sorted(raw_root.rglob("*.json")):
        rel_key = file_path.relative_to(local_root).as_posix()
        if not _matches_filters(rel_key, source, dt):
            continue

        curated_key = _raw_to_curated_key(rel_key)
        target_path = local_root / curated_key

        if target_path.exists() and not overwrite:
            skipped += 1
            continue

        raw_data = json.loads(file_path.read_text(encoding="utf-8"))
        curated_record = transform_raw_record(raw_data)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(json.dumps(curated_record, indent=2), encoding="utf-8")
        processed += 1
        curated_keys.append(curated_key)

    return {
        "storage": "local",
        "processed_count": processed,
        "skipped_count": skipped,
        "curated_keys": curated_keys,
    }


def _s3_object_exists(s3_client: Any, bucket: str, key: str) -> bool:
    try:
        s3_client.head_object(Bucket=bucket, Key=key)
        return True
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code", "")
        if code in ("404", "NoSuchKey"):
            return False
        raise


def _run_s3_elt(
    bucket: str,
    region: str,
    source: str | None,
    dt: str | None,
    overwrite: bool,
) -> dict[str, Any]:
    s3 = boto3.client(
        "s3",
        region_name=region,
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
    )
    prefix = _build_raw_prefix(source, dt)
    paginator = s3.get_paginator("list_objects_v2")

    processed = 0
    skipped = 0
    curated_keys: list[str] = []

    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        for obj in page.get("Contents", []):
            raw_key = obj["Key"]
            if not _matches_filters(raw_key, source, dt):
                continue

            curated_key = _raw_to_curated_key(raw_key)
            if not overwrite and _s3_object_exists(s3, bucket, curated_key):
                skipped += 1
                continue

            response = s3.get_object(Bucket=bucket, Key=raw_key)
            raw_bytes = response["Body"].read().decode("utf-8")
            raw_data = json.loads(raw_bytes)
            curated_record = transform_raw_record(raw_data)

            s3.put_object(
                Bucket=bucket,
                Key=curated_key,
                Body=json.dumps(curated_record, indent=2).encode("utf-8"),
                ContentType="application/json",
            )
            processed += 1
            curated_keys.append(curated_key)

    return {
        "storage": "s3",
        "bucket": bucket,
        "processed_count": processed,
        "skipped_count": skipped,
        "curated_keys": curated_keys,
    }


def run_elt_pipeline(
    source: str | None = None,
    dt: str | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    bucket = os.getenv("S3_BUCKET_NAME", "").strip()
    region = os.getenv("AWS_REGION", "ap-southeast-2").strip()

    if bucket:
        return _run_s3_elt(bucket=bucket, region=region, source=source, dt=dt, overwrite=overwrite)

    local_root = Path(os.getenv("LOCAL_LAKE_DIR", "local_lake"))
    return _run_local_elt(local_root=local_root, source=source, dt=dt, overwrite=overwrite)