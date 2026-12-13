from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


PRODUCTION_FIELDS = (
    "movie_title", "release_year", "director", "cinematographer",
    "production_designer", "colorist", "genre", "camera_models",
    "lens_models", "recording_format", "production_aspect_ratio",
)
SHOT_LEVEL_FIELDS = ("camera_models", "lens_models", "recording_format", "production_aspect_ratio")


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def unknown_field(scope: str = "film") -> dict[str, Any]:
    return {"value": None, "provenance": "unknown", "confidence": None, "evidence": "", "scope": scope}


def empty_payload() -> dict[str, Any]:
    return {name: unknown_field("shot" if name in SHOT_LEVEL_FIELDS else "film") for name in PRODUCTION_FIELDS}


def validate_payload(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for name in PRODUCTION_FIELDS:
        field = payload.get(name)
        if not isinstance(field, dict):
            errors.append(f"{name} must be a field object")
            continue
        provenance = field.get("provenance")
        if provenance not in {"verified", "measured", "inferred", "unknown"}:
            errors.append(f"{name}.provenance is invalid")
        if provenance == "unknown" and field.get("value") not in (None, "", [], {}):
            errors.append(f"{name}.value must be empty when unknown")
        if provenance == "verified" and not field.get("evidence"):
            errors.append(f"{name}.evidence is required for verified data")
        if provenance == "verified" and not field.get("source_url"):
            errors.append(f"{name}.source_url is required for verified data")
        scope = field.get("scope", "film")
        if scope not in {"film", "shot"}:
            errors.append(f"{name}.scope is invalid")
    return errors


def validate_record(record: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for key in ("image_sha256", "source_key", "status", "payload"):
        if key not in record:
            errors.append(f"missing {key}")
    if record.get("status") not in {"unresolved", "verified", "partial"}:
        errors.append("status must be unresolved, partial or verified")
    if record.get("status") == "verified" and not record.get("source_url"):
        errors.append("source_url is required for verified records")
    if isinstance(record.get("payload"), dict):
        errors.extend(validate_payload(record["payload"]))
    return errors


def make_unresolved(image_sha256: str, source_key: str = "unresolved") -> dict[str, Any]:
    return {
        "image_sha256": image_sha256,
        "source_key": source_key,
        "source_url": "",
        "source_kind": "unknown",
        "status": "unresolved",
        "retrieved_utc": now_utc(),
        "payload": empty_payload(),
    }


def load_manifest(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    records = data if isinstance(data, list) else data.get("records", [])
    if not isinstance(records, list):
        raise ValueError("Production manifest must be a list or an object with records")
    for index, record in enumerate(records):
        errors = validate_record(record)
        if errors:
            raise ValueError(f"Record {index} is invalid: {'; '.join(errors)}")
    return records
