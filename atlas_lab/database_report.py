from __future__ import annotations

import argparse
import html
import sqlite3
from pathlib import Path


def generate(database: Path, destination: Path) -> None:
    connection = sqlite3.connect(database)
    connection.row_factory = sqlite3.Row
    counts = {
        "images": connection.execute("SELECT COUNT(*) FROM images").fetchone()[0],
        "analyses": connection.execute("SELECT COUNT(*) FROM analyses WHERE status='completed'").fetchone()[0],
        "pending": connection.execute("SELECT COUNT(*) FROM jobs WHERE status IN ('pending','running')").fetchone()[0],
        "failed": connection.execute("SELECT COUNT(*) FROM jobs WHERE status='failed'").fetchone()[0],
        "tags": connection.execute("SELECT COUNT(*) FROM tags").fetchone()[0],
    }
    rows = connection.execute("""SELECT i.filename, a.model, a.prompt_version, a.status, a.processing_seconds,
        (SELECT COUNT(*) FROM tags t WHERE t.analysis_id=a.id) AS tag_count
        FROM images i LEFT JOIN analyses a ON a.image_sha256=i.image_sha256 ORDER BY i.filename""").fetchall()
    table = "".join(
        f"<tr><td>{html.escape(row['filename'])}</td><td>{html.escape(row['status'] or 'not analyzed')}</td>"
        f"<td>{html.escape(row['model'] or '')}</td><td>{html.escape(row['prompt_version'] or '')}</td>"
        f"<td>{row['processing_seconds'] or ''}</td><td>{row['tag_count'] or 0}</td></tr>"
        for row in rows
    )
    document = (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'><title>HOS ATLAS Core Review</title>"
        "<style>body{font-family:Segoe UI,Arial,sans-serif;background:#151719;color:#e8e8e8;padding:24px}"
        "h1{margin:0 0 8px}.intro{color:#aeb4b8}.stats{display:flex;flex-wrap:wrap;gap:12px;margin:20px 0}"
        ".stat{background:#293238;border:1px solid #46535a;border-radius:8px;padding:14px 18px;min-width:120px}.number{font-size:25px;color:#c5edf8}.label{font-size:12px;color:#aeb4b8}"
        "table{width:100%;border-collapse:collapse;background:#222629;border-radius:8px;overflow:hidden}th,td{padding:10px;border-bottom:1px solid #3a4145;text-align:left}th{color:#a7d6e5}"
        "</style></head><body><h1>HOS ATLAS — Core Review</h1>"
        "<p class='intro'>SQLite database checkpoint · non-destructive image registry · resumable analysis jobs</p>"
        f"<div class='stats'><div class='stat'><div class='number'>{counts['images']}</div><div class='label'>images</div></div>"
        f"<div class='stat'><div class='number'>{counts['analyses']}</div><div class='label'>completed analyses</div></div>"
        f"<div class='stat'><div class='number'>{counts['tags']}</div><div class='label'>canonical tags</div></div>"
        f"<div class='stat'><div class='number'>{counts['pending']}</div><div class='label'>pending jobs</div></div>"
        f"<div class='stat'><div class='number'>{counts['failed']}</div><div class='label'>failed jobs</div></div></div>"
        f"<table><thead><tr><th>Image</th><th>Status</th><th>Model</th><th>Prompt</th><th>Seconds</th><th>Tags</th></tr></thead><tbody>{table}</tbody></table>"
        "</body></html>"
    )
    connection.close()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(document, encoding="utf-8")
    print(f"Wrote {destination}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a visual Phase 03 database report")
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_CORE_REVIEW.html"))
    args = parser.parse_args()
    generate(args.database, args.destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
