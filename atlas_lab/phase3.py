from __future__ import annotations

import argparse
import json
from pathlib import Path

from .backends import MockBackend, OllamaBackend
from .database import AtlasDatabase
from .image_metrics import discover_images, measure_image, sha256_file
from .prompt import PROMPT_VERSION
from .run_lab import build_record, cache_path


def main() -> int:
    parser = argparse.ArgumentParser(description="HOS ATLAS Phase 03 Core")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--output", type=Path, default=Path("output/vision_lab"))
    parser.add_argument("--backend", choices=("mock", "ollama"), default="ollama")
    parser.add_argument("--model", default="qwen2.5vl:3b")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error(f"Reference folder does not exist: {args.folder}")
    images = discover_images(args.folder)
    if args.limit > 0:
        images = images[:args.limit]
    backend = MockBackend() if args.backend == "mock" else OllamaBackend(args.model)
    db = AtlasDatabase(args.database)
    try:
        for image in images:
            digest = sha256_file(image)
            db.upsert_image(digest, image, measure_image(image))
            db.ensure_job(digest, backend.name, PROMPT_VERSION)
        db.connection.commit()
        summary_before = db.summary()
        jobs = db.pending_jobs(backend.name, PROMPT_VERSION)
        print(f"Registered {len(images)} images; pending jobs: {len(jobs)}")
        if args.dry_run:
            print(json.dumps({"database": str(args.database), **summary_before}, indent=2))
            return 0
        for job in jobs:
            row = db.image_row(job["image_sha256"])
            if not row:
                db.fail(job["id"], "Image record missing")
                continue
            db.mark_running(job["id"])
            try:
                record = build_record(Path(row["path"]), args.output, backend)
                db.complete(job["id"], record)
            except Exception as exc:
                db.fail(job["id"], str(exc))
                raise
        print(json.dumps({"database": str(args.database), **db.summary()}, indent=2))
        return 0
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
