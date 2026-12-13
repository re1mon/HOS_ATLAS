from __future__ import annotations

import argparse
import csv
import json
import platform
import sys
import time
from pathlib import Path

from .backends import MockBackend, OllamaBackend
from .image_metrics import discover_images, measure_image, sha256_file
from .models import AnalysisRecord, FieldValue
from .prompt import ANALYSIS_PROMPT, PROMPT_VERSION
from .tagging import derive_tags
from .technical import detect_contact_sheet
from .telemetry import write_run_metadata


def cache_path(output_root: Path, image_hash: str, model: str, prompt_version: str = PROMPT_VERSION) -> Path:
    safe_model = "".join(character if character.isalnum() else "_" for character in model)
    return output_root / "cache" / f"{image_hash[:16]}__{safe_model}__{prompt_version}.json"


def field_from_dict(value: dict) -> FieldValue:
    allowed = {"value", "provenance", "confidence", "evidence"}
    payload = {key: value.get(key) for key in allowed if key in value}
    payload.setdefault("value", "")
    payload.setdefault("provenance", "unknown")
    payload.setdefault("confidence", None)
    payload.setdefault("evidence", "")
    confidence = payload.get("confidence")
    if isinstance(confidence, bool):
        payload["confidence"] = None
    elif confidence is not None and not isinstance(confidence, (int, float)):
        try:
            payload["confidence"] = float(confidence)
        except (TypeError, ValueError):
            payload["confidence"] = None
    if payload.get("provenance") == "unknown" and payload.get("value") not in (None, "", [], {}):
        payload["value"] = [] if isinstance(payload["value"], list) else ""
    return FieldValue(**payload)


def environment() -> dict[str, str]:
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
    }


def build_record(
    path: Path,
    output_root: Path,
    backend,
    use_cache: bool = True,
    prompt_text: str = ANALYSIS_PROMPT,
    prompt_version: str = PROMPT_VERSION,
) -> AnalysisRecord:
    started = time.perf_counter()
    digest = sha256_file(path)
    cached = cache_path(output_root, digest, backend.name, prompt_version)
    if use_cache and cached.exists():
        data = _decode_record(json.loads(cached.read_text(encoding="utf-8")))
        media_field = data.get("visual", {}).get("media_type")
        media_value = media_field.value if isinstance(media_field, FieldValue) else ""
        data["tags"] = derive_tags(data["visual"])
        if detect_contact_sheet(path):
            data["tags"]["media_type"] = ["contact-sheet"]
        data["prompt_version"] = prompt_version
        recovered_media = data["tags"].get("media_type", []) != ["unknown"]
        if (media_value and "|" not in str(media_value)) or recovered_media:
            record = AnalysisRecord(**data)
            (output_root / "json" / f"{record.image_id}.json").write_text(record.to_json() + "\n", encoding="utf-8")
            return record
    technical = measure_image(path)
    technical_fields = {
        key: FieldValue(value=value, provenance="measured", confidence=1.0, evidence="Calculated from image/file data.")
        for key, value in technical.items()
        if key != "measurement_warning"
    }
    try:
        visual_raw = backend.analyze(path, prompt_text)
    except ValueError as exc:
        if "malformed JSON" not in str(exc):
            raise
        retry_prompt = prompt_text + "\nIMPORTANT RETRY: Return exactly one complete JSON object. Do not add Markdown, commentary, trailing text, or incomplete fields."
        try:
            visual_raw = backend.analyze(path, retry_prompt)
        except ValueError as retry_exc:
            if "malformed JSON" not in str(retry_exc):
                raise
            compact_prompt = """You are HOS ATLAS. Return one compact JSON object only. Classify the image's visible media and artwork characteristics. Do not describe the scene at length. Use concise evidence of 12 words or fewer. Every field must contain value, provenance and confidence. Provenance is inferred or unknown. Use unknown when unsupported. A poster, movie poster, film poster, title card, or poster design is graphic-design; a visible photographed movie scene is film-frame. The media_type value must be exactly one of: photography, film-frame, television-frame, animation-frame, concept-art, illustration, painting, drawing, matte-painting, 3d-render, game-screenshot, graphic-design, unknown. The art_medium value must be exactly one of: oil-painting, acrylic, watercolor, gouache, ink, pencil, charcoal, collage, digital-painting, 3d-art, mixed-media, unknown.
{"media_type":{"value":"unknown","provenance":"unknown","confidence":null,"evidence":""},"art_medium":{"value":"unknown","provenance":"unknown","confidence":null,"evidence":""},"art_style":{"value":[],"provenance":"unknown","confidence":null,"evidence":""}}"""
            visual_raw = backend.analyze(path, compact_prompt)
            visual_raw["_normalization_note"] = "Used compact media classification fallback after full structured response failed."
    visual_fields = {
        key: FieldValue(
            value=([] if isinstance(value, list) else "") if value not in (None, "", [], {}) else value,
            provenance="unknown",
            confidence=None,
            evidence="No model inference performed.",
        )
        for key, value in visual_raw.items()
        if key not in {"backend_note", "_normalization_note"} and isinstance(value, dict) is False
    }
    for key, value in visual_raw.items():
        if key in {"backend_note", "_normalization_note"} or not isinstance(value, dict):
            continue
        visual_fields[key] = field_from_dict(value)
    record = AnalysisRecord(
        image_id=digest[:16],
        image_path=str(path),
        image_sha256=digest,
        model=backend.name,
        prompt_version=prompt_version,
        processing_seconds=round(time.perf_counter() - started, 4),
        technical=technical_fields,
        visual=visual_fields,
        tags=derive_tags(visual_fields),
        notes=" ".join(filter(None, [visual_raw.get("backend_note", ""), visual_raw.get("_normalization_note", "")])),
    )
    if detect_contact_sheet(path):
        record.tags["media_type"] = ["contact-sheet"]
        record.notes = " ".join(filter(None, [record.notes, "Deterministic contact-sheet grid detected."]))
    errors = record.validate()
    if errors:
        raise ValueError(f"Invalid record for {path.name}: {'; '.join(errors)}")
    destination = output_root / "json" / f"{record.image_id}.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(record.to_json() + "\n", encoding="utf-8")
    cached.parent.mkdir(parents=True, exist_ok=True)
    cached.write_text(record.to_json() + "\n", encoding="utf-8")
    return record


def _decode_record(data: dict) -> dict:
    for group in ("technical", "visual"):
        data[group] = {
            key: field_from_dict(value) if isinstance(value, dict) else value
            for key, value in data[group].items()
        }
    return data


def export_csv(records: list[AnalysisRecord], destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for record in records:
        row = {
            "image_id": record.image_id,
            "image_path": record.image_path,
            "model": record.model,
            "processing_seconds": record.processing_seconds,
            "notes": record.notes,
        }
        row.update({f"technical_{key}": field.value for key, field in record.technical.items()})
        row.update({f"visual_{key}": field.value for key, field in record.visual.items()})
        row.update({f"tags_{key}": ", ".join(values) for key, values in record.tags.items()})
        rows.append(row)
    fieldnames = sorted({key for row in rows for key in row})
    with destination.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def export_review_template(records: list[AnalysisRecord], destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "image_id", "image_path", "model", "overall_score_0_to_2",
        "subjects_score_0_to_2", "environment_score_0_to_2", "mood_score_0_to_2",
        "lighting_score_0_to_2", "shot_size_score_0_to_2", "camera_angle_score_0_to_2",
        "composition_score_0_to_2", "hallucination_yes_no", "corrections", "review_notes",
    ]
    with destination.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for record in records:
            writer.writerow({
                "image_id": record.image_id,
                "image_path": record.image_path,
                "model": record.model,
                "hallucination_yes_no": "",
                "corrections": "",
                "review_notes": "",
            })


def main() -> int:
    parser = argparse.ArgumentParser(description="HOS ATLAS Phase 01 Vision Lab")
    parser.add_argument("folder", type=Path, help="Folder containing reference images")
    parser.add_argument("--output", type=Path, default=Path("output/vision_lab"))
    parser.add_argument("--limit", type=int, default=0, help="Process at most N images; 0 means all")
    parser.add_argument("--dry-run", action="store_true", help="List images without processing")
    parser.add_argument("--backend", choices=("mock", "ollama"), default="mock")
    parser.add_argument("--model", default="qwen2.5vl:3b", help="Local model name for --backend ollama")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434/api/generate")
    parser.add_argument("--no-cache", action="store_true", help="Force fresh inference and write to the selected output")
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error(f"Reference folder does not exist: {args.folder}")
    images = discover_images(args.folder)
    if args.limit > 0:
        images = images[:args.limit]
    print(f"HOS ATLAS Vision Lab {PROMPT_VERSION}")
    print(json.dumps(environment(), indent=2))
    print(f"Images discovered: {len(images)}")
    if args.dry_run:
        for image in images:
            print(image)
        return 0
    backend = MockBackend() if args.backend == "mock" else OllamaBackend(args.model, args.ollama_url)
    cache_hits = sum(1 for image in images if cache_path(args.output, sha256_file(image), backend.name).exists())
    batch_started = time.perf_counter()
    records = []
    failures = []
    for image in images:
        try:
            records.append(build_record(image, args.output, backend, use_cache=not args.no_cache))
        except Exception as exc:
            args.output.mkdir(parents=True, exist_ok=True)
            failure = {
                "image_path": str(image),
                "model": backend.name,
                "prompt_version": PROMPT_VERSION,
                "error_type": type(exc).__name__,
                "error": str(exc),
            }
            failures.append(failure)
            print(f"FAILED {image.name}: {type(exc).__name__}: {exc}")
    batch_finished = time.perf_counter()
    export_csv(records, args.output / "atlas_report.csv")
    export_review_template(records, args.output / "human_evaluation_template.csv")
    write_run_metadata(
        args.output / "run_metadata.json",
        started=batch_started,
        finished=batch_finished,
        image_count=len(records),
        cache_hits=cache_hits,
        model=backend.name,
        prompt_version=PROMPT_VERSION,
        output_root=args.output,
    )
    manifest = {
        "prompt_version": PROMPT_VERSION,
        "backend": backend.name,
        "image_count": len(records),
        "records": [record.image_id for record in records],
    }
    (args.output / "manifest.json").parent.mkdir(parents=True, exist_ok=True)
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    (args.output / "failures.json").write_text(json.dumps(failures, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(records)} JSON records and {args.output / 'atlas_report.csv'}")
    if failures:
        print(f"WARNING: {len(failures)} images failed; see {args.output / 'failures.json'}")
    if args.backend == "mock":
        print("NOTE: mock output; no AI model was used.")
    else:
        print(f"NOTE: real local inference completed with {backend.name}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
