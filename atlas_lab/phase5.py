from __future__ import annotations

import argparse
import json
from pathlib import Path

from .database import AtlasDatabase
from .eagle import EagleClient, build_write_plan


def main() -> None:
    parser = argparse.ArgumentParser(description="HOS ATLAS Phase 05 Eagle integration preview")
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--output", type=Path, default=Path("output/atlas_eagle_plan.json"))
    parser.add_argument("--base-url", default="http://localhost:41595")
    args = parser.parse_args()

    db = AtlasDatabase(args.database)
    status = EagleClient(args.base_url).probe()
    records = [dict(row) for row in db.production_records()]
    plan = build_write_plan(records)
    result = {
        "api": {"available": status.available, "base_url": status.base_url, "message": status.message},
        "library": {"images": db.summary()["images"], "production_records": len(records)},
        "plan": plan,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    db.close()


if __name__ == "__main__":
    main()
