from __future__ import annotations

import argparse
import json
from pathlib import Path

from .database import AtlasDatabase
from .tagging import canonicalize_tags


def build_changes(database: Path, source: Path) -> list[dict]:
    payload = json.loads(source.read_text(encoding="utf-8"))
    db = AtlasDatabase(database)
    changes = []
    for record in payload.get("records", []):
        analysis = db.connection.execute("SELECT id FROM analyses WHERE image_sha256=? AND status='completed'", (record["image_sha256"],)).fetchone()
        if not analysis:
            changes.append({"filename": record.get("filename", ""), "status": "skipped", "reason": "no completed analysis"})
            continue
        current = {(row["category"], row["term_id"]) for row in db.connection.execute("SELECT category, term_id FROM tags WHERE analysis_id=?", (analysis[0],))}
        review = record.get("review", {})
        rejected = {tuple(value.split(":", 1)) for value in review.get("rejected", []) if ":" in value}
        added = set()
        for value in review.get("added", []):
            if ":" in value:
                category, term = value.split(":", 1)
                normalized = canonicalize_tags({category.strip(): [term.strip()]})
                added.update((category.strip(), item) for item in normalized.get(category.strip(), []))
        next_tags = (current - rejected) | added
        changes.append({"filename": record.get("filename", ""), "analysis_id": analysis[0], "removed": sorted(rejected & current), "added": sorted(added - current), "result_count": len(next_tags), "status": "ready"})
    db.close()
    return changes


def apply(database: Path, changes: list[dict]) -> None:
    db = AtlasDatabase(database)
    for change in changes:
        if change.get("status") != "ready":
            continue
        analysis_id = change["analysis_id"]
        for category, term in change["removed"]:
            db.connection.execute("DELETE FROM tags WHERE analysis_id=? AND category=? AND term_id=?", (analysis_id, category, term))
        for category, term in change["added"]:
            db.connection.execute("INSERT OR IGNORE INTO tags(analysis_id,category,term_id) VALUES(?,?,?)", (analysis_id, category, term))
    db.connection.commit()
    db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview or apply exported ATLAS tag corrections")
    parser.add_argument("source", type=Path, help="Exported atlas_tag_review.json")
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--apply", action="store_true", help="Apply the previewed changes to the project database")
    args = parser.parse_args()
    changes = build_changes(args.database, args.source)
    if args.apply:
        apply(args.database, changes)
    print(json.dumps({"mode": "apply" if args.apply else "preview", "changes": changes, "ready": sum(item.get("status") == "ready" for item in changes)}, indent=2))


if __name__ == "__main__":
    main()
