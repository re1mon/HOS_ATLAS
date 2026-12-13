from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS schema_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS images (
    image_sha256 TEXT PRIMARY KEY,
    path TEXT NOT NULL,
    filename TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    width INTEGER,
    height INTEGER,
    format TEXT,
    first_seen_utc TEXT NOT NULL,
    last_seen_utc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    image_sha256 TEXT NOT NULL REFERENCES images(image_sha256),
    model TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    status TEXT NOT NULL,
    processing_seconds REAL NOT NULL,
    result_json TEXT NOT NULL,
    created_utc TEXT NOT NULL,
    UNIQUE(image_sha256, model, prompt_version)
);
CREATE TABLE IF NOT EXISTS tags (
    analysis_id INTEGER NOT NULL REFERENCES analyses(id) ON DELETE CASCADE,
    category TEXT NOT NULL,
    term_id TEXT NOT NULL,
    PRIMARY KEY(analysis_id, category, term_id)
);
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    image_sha256 TEXT NOT NULL REFERENCES images(image_sha256),
    model TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    attempts INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    updated_utc TEXT NOT NULL,
    UNIQUE(image_sha256, model, prompt_version)
);
CREATE TABLE IF NOT EXISTS production_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    image_sha256 TEXT NOT NULL REFERENCES images(image_sha256) ON DELETE CASCADE,
    source_key TEXT NOT NULL,
    source_url TEXT NOT NULL DEFAULT '',
    source_kind TEXT NOT NULL DEFAULT 'unknown',
    status TEXT NOT NULL DEFAULT 'unresolved',
    payload_json TEXT NOT NULL,
    retrieved_utc TEXT NOT NULL,
    created_utc TEXT NOT NULL,
    UNIQUE(image_sha256, source_key)
);
"""


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


class AtlasDatabase:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path)
        self.connection.row_factory = sqlite3.Row
        self.connection.executescript(SCHEMA)
        self.connection.execute("INSERT OR REPLACE INTO schema_meta(key, value) VALUES('version', '1')")
        self.connection.commit()

    def close(self) -> None:
        self.connection.close()

    def upsert_image(self, image_sha256: str, path: Path, metrics: dict[str, Any]) -> None:
        now = now_utc()
        self.connection.execute(
            """INSERT INTO images(image_sha256,path,filename,file_size_bytes,width,height,format,first_seen_utc,last_seen_utc)
               VALUES(?,?,?,?,?,?,?,?,?)
               ON CONFLICT(image_sha256) DO UPDATE SET path=excluded.path, filename=excluded.filename,
               file_size_bytes=excluded.file_size_bytes, width=excluded.width, height=excluded.height,
               format=excluded.format, last_seen_utc=excluded.last_seen_utc""",
            (image_sha256, str(path), path.name, metrics.get("file_size_bytes", 0), metrics.get("width"),
             metrics.get("height"), metrics.get("format"), now, now),
        )

    def ensure_job(self, image_sha256: str, model: str, prompt_version: str) -> None:
        self.connection.execute(
            "INSERT OR IGNORE INTO jobs(image_sha256,model,prompt_version,updated_utc) VALUES(?,?,?,?)",
            (image_sha256, model, prompt_version, now_utc()),
        )

    def pending_jobs(self, model: str, prompt_version: str) -> list[sqlite3.Row]:
        return list(self.connection.execute(
            "SELECT * FROM jobs WHERE model=? AND prompt_version=? AND status IN ('pending','failed') ORDER BY id",
            (model, prompt_version),
        ))

    def image_row(self, image_sha256: str) -> sqlite3.Row | None:
        return self.connection.execute("SELECT * FROM images WHERE image_sha256=?", (image_sha256,)).fetchone()

    def mark_running(self, job_id: int) -> None:
        self.connection.execute("UPDATE jobs SET status='running', attempts=attempts+1, error=NULL, updated_utc=? WHERE id=?", (now_utc(), job_id))
        self.connection.commit()

    def complete(self, job_id: int, record) -> None:
        created = now_utc()
        cursor = self.connection.execute(
            """INSERT INTO analyses(image_sha256,model,prompt_version,status,processing_seconds,result_json,created_utc)
               VALUES(?,?,?,?,?,?,?) ON CONFLICT(image_sha256,model,prompt_version) DO UPDATE SET status=excluded.status,
               processing_seconds=excluded.processing_seconds,result_json=excluded.result_json,created_utc=excluded.created_utc""",
            (record.image_sha256, record.model, record.prompt_version, "completed", record.processing_seconds, record.to_json(), created),
        )
        analysis = self.connection.execute(
            "SELECT id FROM analyses WHERE image_sha256=? AND model=? AND prompt_version=?",
            (record.image_sha256, record.model, record.prompt_version),
        ).fetchone()
        self.connection.execute("DELETE FROM tags WHERE analysis_id=?", (analysis[0],))
        for category, values in record.tags.items():
            for term_id in values:
                self.connection.execute("INSERT OR IGNORE INTO tags(analysis_id,category,term_id) VALUES(?,?,?)", (analysis[0], category, term_id))
        self.connection.execute("UPDATE jobs SET status='completed', error=NULL, updated_utc=? WHERE id=?", (created, job_id))
        self.connection.commit()

    def fail(self, job_id: int, error: str) -> None:
        self.connection.execute("UPDATE jobs SET status='failed', error=?, updated_utc=? WHERE id=?", (error[:2000], now_utc(), job_id))
        self.connection.commit()

    def summary(self) -> dict[str, int]:
        return {
            "images": self.connection.execute("SELECT COUNT(*) FROM images").fetchone()[0],
            "analyses": self.connection.execute("SELECT COUNT(*) FROM analyses WHERE status='completed'").fetchone()[0],
            "pending_jobs": self.connection.execute("SELECT COUNT(*) FROM jobs WHERE status='pending'").fetchone()[0],
            "failed_jobs": self.connection.execute("SELECT COUNT(*) FROM jobs WHERE status='failed'").fetchone()[0],
            "tags": self.connection.execute("SELECT COUNT(*) FROM tags").fetchone()[0],
            "production_records": self.connection.execute("SELECT COUNT(*) FROM production_records").fetchone()[0],
            "verified_production_records": self.connection.execute("SELECT COUNT(*) FROM production_records WHERE status='verified'").fetchone()[0],
        }

    def save_production_record(self, record: dict[str, Any]) -> None:
        self.connection.execute(
            """INSERT INTO production_records(
               image_sha256,source_key,source_url,source_kind,status,payload_json,retrieved_utc,created_utc
               ) VALUES(?,?,?,?,?,?,?,?)
               ON CONFLICT(image_sha256,source_key) DO UPDATE SET
               source_url=excluded.source_url, source_kind=excluded.source_kind,
               status=excluded.status, payload_json=excluded.payload_json,
               retrieved_utc=excluded.retrieved_utc""",
            (record["image_sha256"], record["source_key"], record.get("source_url", ""),
             record.get("source_kind", "unknown"), record["status"],
             json.dumps(record["payload"], ensure_ascii=False, sort_keys=True),
             record["retrieved_utc"], now_utc()),
        )
        self.connection.commit()

    def production_records(self) -> list[sqlite3.Row]:
        return list(self.connection.execute(
            "SELECT production_records.*, images.filename FROM production_records "
            "JOIN images ON images.image_sha256=production_records.image_sha256 ORDER BY images.filename"
        ))
