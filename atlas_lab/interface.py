from __future__ import annotations

import argparse
import json
from pathlib import Path

from .discovery import write_report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", type=Path, default=Path("output/atlas_discovery_index.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_INTERFACE_REVIEW.html"))
    args = parser.parse_args()
    items = json.loads(args.index.read_text(encoding="utf-8"))["items"]
    write_report(items, args.destination, "HOS ATLAS — Phase 07 / ATLAS Interface")
    print(f"Wrote {args.destination}")


if __name__ == "__main__":
    main()
