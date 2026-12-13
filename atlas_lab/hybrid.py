from __future__ import annotations

from pathlib import Path
from typing import Any

from .key_classifier import classify, train
from .tagging import add_face_contrast_tag, add_tonal_key_tags, derive_tags


def build_hybrid_tags(
    record: dict[str, Any],
    image_path: Path,
    face_lighting: dict[str, Any],
    calibration_records: list[dict[str, Any]],
    pixel_model: dict[str, Any] | None,
) -> tuple[dict[str, list[str]], dict[str, Any]]:
    """Build canonical tags and preserve the source of each hybrid decision."""
    visual = record.get("visual", {})
    tags = add_face_contrast_tag(derive_tags(visual), face_lighting)
    calibration = next((item["calibration"] for item in calibration_records if item["image_sha256"] == record.get("image_sha256")), None)
    pixel = classify(pixel_model, image_path, record["image_sha256"]) if pixel_model else None
    if calibration:
        tonal = {"major": calibration["major"], "minor": calibration["minor"]}
        tonal_source = "human_calibration"
        tonal_confidence = 1.0
    elif pixel:
        tonal = pixel
        tonal_source = "pixel_classifier"
        tonal_confidence = pixel.get("confidence")
    else:
        tags = add_tonal_key_tags(tags, image_path)
        tonal = {"major": tags["major_key"][0], "minor": tags["minor_key"][0]}
        tonal_source = "pixel_threshold_fallback"
        tonal_confidence = None
    tags["major_key"] = [tonal["major"]]
    tags["minor_key"] = [tonal["minor"]]
    ai_major = visual.get("major_key", {}).get("value", "") if isinstance(visual.get("major_key"), dict) else visual.get("major_key", "")
    ai_minor = visual.get("minor_key", {}).get("value", "") if isinstance(visual.get("minor_key"), dict) else visual.get("minor_key", "")
    disagreements = []
    if pixel and str(ai_major).lower().strip() and str(ai_major).lower().strip() != pixel["major"]:
        disagreements.append("overall_key")
    if pixel and str(ai_minor).lower().strip() and str(ai_minor).lower().strip() != pixel["minor"]:
        disagreements.append("image_contrast")
    provenance = {
        "semantic_tags": {"source": "vision_model", "model": record.get("model", "unknown")},
        "tonal_tags": {"source": tonal_source, "confidence": tonal_confidence, "pixel_prediction": pixel, "vision_prediction": {"overall_key": ai_major, "image_contrast": ai_minor}},
        "face_contrast_ratio": {"source": "face_side_measurement" if face_lighting.get("status") == "measured" else "unavailable", "status": face_lighting.get("status")},
        "disagreements": disagreements,
    }
    return tags, provenance
