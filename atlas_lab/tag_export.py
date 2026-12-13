from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Any

from .database import AtlasDatabase
from .tagging import default_vocabulary


def _label_map() -> dict[tuple[str, str], str]:
    vocabulary = default_vocabulary()
    return {
        (category, term["id"]): term["label"]
        for category, spec in vocabulary.get("categories", {}).items()
        for term in spec.get("terms", [])
    }


def export_tag_manifest(database: Path, destination: Path, model: str | None = None, prompt_version: str | None = None) -> dict[str, Any]:
    """Export one current, library-ready tag record per image.

    The database intentionally retains older analyses for comparison. This export
    selects only completed records from the requested model/prompt pair and
    prevents superseded runs from leaking into a future library integration.
    """
    db = AtlasDatabase(database)
    clauses = ["a.status='completed'"]
    params: list[str] = []
    if model:
        clauses.append("a.model=?")
        params.append(model)
    if prompt_version:
        clauses.append("a.prompt_version=?")
        params.append(prompt_version)
    rows = db.connection.execute(
        "SELECT a.id, a.image_sha256, a.model, a.prompt_version, a.processing_seconds, "
        "a.result_json, i.path, i.filename FROM analyses a JOIN images i "
        f"ON i.image_sha256=a.image_sha256 WHERE {' AND '.join(clauses)} "
        "ORDER BY i.filename",
        params,
    ).fetchall()
    label_map = _label_map()
    items = []
    category_counts: Counter[str] = Counter()
    term_counts: Counter[str] = Counter()
    for row in rows:
        tag_rows = db.connection.execute(
            "SELECT category, term_id FROM tags WHERE analysis_id=? ORDER BY category, term_id",
            (row["id"],),
        ).fetchall()
        tags = [{"category": tag["category"], "id": tag["term_id"], "label": label_map.get((tag["category"], tag["term_id"]), tag["term_id"])} for tag in tag_rows]
        for tag in tags:
            category_counts[tag["category"]] += 1
            term_counts[f"{tag['category']}:{tag['id']}"] += 1
        result = json.loads(row["result_json"])
        visual = result.get("visual", {})
        items.append({
            "image_sha256": row["image_sha256"],
            "filename": row["filename"],
            "image_path": row["path"],
            "model": row["model"],
            "prompt_version": row["prompt_version"],
            "processing_seconds": row["processing_seconds"],
            "tags": tags,
            "tag_ids": [f"{tag['category']}:{tag['id']}" for tag in tags],
            "visual_confidence": {
                key: field.get("confidence")
                for key, field in visual.items()
                if isinstance(field, dict) and field.get("confidence") is not None
            },
        })
    payload = {
        "schema_version": 1,
        "purpose": "Current ATLAS automatic tagging output. No library has been modified.",
        "source_database": str(database),
        "selection": {"model": model, "prompt_version": prompt_version},
        "image_count": len(items),
        "tag_count": sum(len(item["tags"]) for item in items),
        "category_counts": dict(sorted(category_counts.items())),
        "term_counts": dict(sorted(term_counts.items())),
        "items": items,
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    db.close()
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Export the current ATLAS automatic tags")
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--destination", type=Path, default=Path("output/atlas_tag_manifest.json"))
    parser.add_argument("--model", default="ollama:qwen2.5vl:3b")
    parser.add_argument("--prompt-version", default="vision-lab-v6")
    args = parser.parse_args()
    payload = export_tag_manifest(args.database, args.destination, args.model, args.prompt_version)
    print(json.dumps({"destination": str(args.destination), "image_count": payload["image_count"], "tag_count": payload["tag_count"], "categories": payload["category_counts"]}, indent=2))


if __name__ == "__main__":
    main()
