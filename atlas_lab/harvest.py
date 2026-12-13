from __future__ import annotations

import argparse
import json
from pathlib import Path

from .image_metrics import discover_images, measure_image, sha256_file


def build_manifest(folder: Path) -> dict:
    files = []
    for path in discover_images(folder):
        files.append({"filename": path.name, "relative_path": str(path.relative_to(folder)), "sha256": sha256_file(path), "metrics": measure_image(path)})
    return {"source_folder": str(folder), "mode": "read-only-handoff", "files": files, "copied": 0, "moved": 0}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path, default=Path("reference_images"), nargs="?")
    parser.add_argument("--destination", type=Path, default=Path("output/atlas_harvest_manifest.json"))
    args = parser.parse_args()
    manifest = build_manifest(args.folder)
    args.destination.parent.mkdir(parents=True, exist_ok=True)
    args.destination.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"files": len(manifest["files"]), "copied": 0, "moved": 0, "destination": str(args.destination)}, indent=2))


if __name__ == "__main__":
    main()
