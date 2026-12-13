from __future__ import annotations

import argparse
import json
from pathlib import Path

from .database import AtlasDatabase
from .image_metrics import measure_image, sha256_file
from .run_lab import _decode_record
from .models import AnalysisRecord


def main() -> None:
    parser = argparse.ArgumentParser(description="Import cached Vision Lab records into the ATLAS database")
    parser.add_argument("folder", type=Path, default=Path("output/vision_lab_v3"), nargs="?")
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    args = parser.parse_args()
    db = AtlasDatabase(args.database)
    imported = 0
    manifest_path = args.folder / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        record_names = {f"{image_id}.json" for image_id in manifest.get("records", [])}
        paths = [path for path in (args.folder / "json").glob("*.json") if path.name in record_names]
    else:
        paths = list((args.folder / "json").glob("*.json"))
    for path in sorted(paths):
        data = _decode_record(json.loads(path.read_text(encoding="utf-8")))
        record = AnalysisRecord(**data)
        image = Path(record.image_path)
        db.upsert_image(record.image_sha256, image, measure_image(image))
        old = db.connection.execute("SELECT id FROM analyses WHERE image_sha256=? AND status='completed'", (record.image_sha256,)).fetchall()
        for analysis in old:
            db.connection.execute("DELETE FROM tags WHERE analysis_id=?", (analysis[0],))
        db.connection.execute("UPDATE analyses SET status='superseded' WHERE image_sha256=? AND status='completed'", (record.image_sha256,))
        db.ensure_job(record.image_sha256, record.model, record.prompt_version)
        job = db.connection.execute("SELECT id FROM jobs WHERE image_sha256=? AND model=? AND prompt_version=?", (record.image_sha256, record.model, record.prompt_version)).fetchone()
        db.mark_running(job[0])
        db.complete(job[0], record)
        imported += 1
    print(json.dumps({"records_imported": imported, "summary": db.summary()}, indent=2))
    db.close()


if __name__ == "__main__":
    main()
