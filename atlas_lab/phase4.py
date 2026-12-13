from __future__ import annotations

import argparse
import json
from pathlib import Path

from .database import AtlasDatabase
from .image_metrics import IMAGE_EXTENSIONS, measure_image, sha256_file
from .production import load_manifest, make_unresolved


def main() -> None:
    parser = argparse.ArgumentParser(description="HOS ATLAS Phase 04 production metadata intake")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--manifest", type=Path, help="documented production records JSON")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    db = AtlasDatabase(args.database)
    images = sorted(p for p in args.folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS)
    for image in images:
        digest = sha256_file(image)
        db.upsert_image(digest, image, measure_image(image))
        if not args.dry_run:
            db.save_production_record(make_unresolved(digest))

    imported = 0
    if args.manifest:
        for record in load_manifest(args.manifest):
            if not args.dry_run:
                db.save_production_record(record)
            imported += 1

    result = db.summary()
    result.update({"images_scanned": len(images), "records_imported": imported, "dry_run": args.dry_run})
    print(json.dumps(result, indent=2))
    db.close()


if __name__ == "__main__":
    main()
