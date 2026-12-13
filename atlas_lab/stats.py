from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from .models import FieldValue
from .tagging import derive_tags


def load_tags(cache_dir: Path, prompt_version: str) -> list[dict[str, list[str]]]:
    model_token = "ollama_qwen2_5vl_3b"
    result = []
    for path in sorted(cache_dir.glob(f"*__{model_token}__{prompt_version}.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        visual = {key: FieldValue(**value) for key, value in data["visual"].items()}
        result.append(derive_tags(visual))
    return result


def write_stats(output: Path, versions: list[str], destination: Path) -> None:
    lines = ["# ATLAS Tag Frequency Report", "", "High-frequency tags may indicate useful consistency or model overuse. Human review decides which.", ""]
    for version in versions:
        records = load_tags(output / "cache", version)
        lines.extend([f"## {version}", "", f"Analyzed records: {len(records)}", ""])
        for category in ("framing", "camera_angle", "environment", "lighting", "mood", "composition"):
            counter = Counter(tag for record in records for tag in record[category])
            values = ", ".join(f"{tag} ({count})" for tag, count in counter.most_common()) or "none"
            lines.append(f"- **{category}:** {values}")
        lines.append("")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {destination}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize ATLAS tag frequency")
    parser.add_argument("--output", type=Path, default=Path("output/vision_lab"))
    parser.add_argument("--versions", nargs="+", default=["vision-lab-v2", "vision-lab-v4"])
    parser.add_argument("--destination", type=Path, default=Path("output/vision_lab/TAG_FREQUENCY.md"))
    args = parser.parse_args()
    write_stats(args.output, args.versions, args.destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
