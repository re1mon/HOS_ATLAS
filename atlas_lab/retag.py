from __future__ import annotations

import argparse
import json
from pathlib import Path

from .database import AtlasDatabase
from .hybrid import build_hybrid_tags
from .key_classifier import train


def main() -> None:
    parser = argparse.ArgumentParser(description="Rebuild canonical ATLAS tags from cached analysis records")
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    args = parser.parse_args()
    db = AtlasDatabase(args.database)
    analyses = db.connection.execute("SELECT id, image_sha256, result_json FROM analyses WHERE status='completed' AND model='ollama:qwen2.5vl:3b' AND prompt_version='vision-lab-v6' ORDER BY id").fetchall()
    technical_index = Path("output/atlas_technical_index.json")
    technical = {row["image_sha256"]: row["technical"]["face_lighting"] for row in json.loads(technical_index.read_text(encoding="utf-8"))["items"]} if technical_index.exists() else {}
    calibration_path = Path("config/atlas_key_calibration.json")
    calibration_records = json.loads(calibration_path.read_text(encoding="utf-8"))["records"] if calibration_path.exists() else []
    available_calibration = []
    for record in calibration_records:
        path = Path(record["image_path"]) if record.get("image_path") else Path("reference_images") / record["filename"]
        if path.exists():
            available_calibration.append(record)
    calibration_records = available_calibration
    pixel_model = train(calibration_records) if calibration_records else None
    provenance_records = []
    rows = 0
    for analysis in analyses:
        record = json.loads(analysis["result_json"])
        image = db.image_row(analysis["image_sha256"])
        tags, provenance = build_hybrid_tags(record, Path(image["path"]), technical.get(analysis["image_sha256"], {}), calibration_records, pixel_model)
        provenance_records.append({"image_sha256": analysis["image_sha256"], "filename": image["filename"], **provenance})
        db.connection.execute("DELETE FROM tags WHERE analysis_id=?", (analysis["id"],))
        for category, values in tags.items():
            for term_id in values:
                db.connection.execute("INSERT OR IGNORE INTO tags(analysis_id,category,term_id) VALUES(?,?,?)", (analysis["id"], category, term_id))
                rows += 1
    db.connection.commit()
    provenance_path = Path("output/atlas_tag_provenance.json")
    provenance_path.write_text(json.dumps({"version": 1, "policy": "hybrid-vision-pixel-face", "records": provenance_records}, indent=2), encoding="utf-8")
    print(json.dumps({"analyses_retagged": len(analyses), "canonical_tag_rows": rows, "provenance": str(provenance_path), "disagreement_records": sum(bool(item["disagreements"]) for item in provenance_records), "summary": db.summary()}, indent=2))
    db.close()


if __name__ == "__main__":
    main()
