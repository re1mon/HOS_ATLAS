from __future__ import annotations

import argparse
import json
from pathlib import Path

from .database import AtlasDatabase


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply reviewed major/minor key labels to the current ATLAS tag set")
    parser.add_argument("calibration", type=Path, default=Path("config/atlas_key_calibration.json"), nargs="?")
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    args = parser.parse_args()
    data = json.loads(args.calibration.read_text(encoding="utf-8"))
    db = AtlasDatabase(args.database)
    applied = 0
    for record in data["records"]:
        analysis = db.connection.execute("SELECT id FROM analyses WHERE image_sha256=? AND status='completed' ORDER BY id DESC LIMIT 1", (record["image_sha256"],)).fetchone()
        if not analysis:
            continue
        db.connection.execute("DELETE FROM tags WHERE analysis_id=? AND category IN ('major_key','minor_key')", (analysis[0],))
        calibration = record["calibration"]
        db.connection.execute("INSERT OR IGNORE INTO tags(analysis_id,category,term_id) VALUES(?,?,?)", (analysis[0], "major_key", calibration["major"]))
        db.connection.execute("INSERT OR IGNORE INTO tags(analysis_id,category,term_id) VALUES(?,?,?)", (analysis[0], "minor_key", calibration["minor"]))
        applied += 1
    db.connection.commit()
    summary = db.summary()
    print(json.dumps({"calibrated_records_applied": applied, "summary": summary}, indent=2))
    db.close()


if __name__ == "__main__":
    main()
