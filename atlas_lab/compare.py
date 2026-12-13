from __future__ import annotations

import argparse
import json
from pathlib import Path

from .models import FieldValue
from .tagging import derive_tags


def load_record(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    data["visual"] = {
        key: FieldValue(**value) if isinstance(value, dict) else value
        for key, value in data["visual"].items()
    }
    data["tags"] = derive_tags(data["visual"])
    return data


def compare(output: Path, older: str, newer: str, destination: Path) -> None:
    cache = output / "cache"
    model_token = "ollama_qwen2_5vl_3b"
    old_files = {path.name.split("__")[0]: path for path in cache.glob(f"*__{model_token}__{older}.json")}
    new_files = {path.name.split("__")[0]: path for path in cache.glob(f"*__{model_token}__{newer}.json")}
    ids = sorted(set(old_files) & set(new_files))
    lines = [
        f"# ATLAS Prompt Comparison: {older} vs {newer}",
        "",
        f"Compared images: {len(ids)}",
        "",
        "This report compares model output for the same images. It does not decide which interpretation is correct.",
        "",
    ]
    changed = 0
    for image_id in ids:
        old = load_record(old_files[image_id])
        new = load_record(new_files[image_id])
        filename = Path(old["image_path"]).name
        old_tags = old["tags"]
        new_tags = new["tags"]
        if old_tags != new_tags:
            changed += 1
        lines.extend([
            f"## {filename}",
            "",
            f"- Framing: `{old_tags['framing']}` -> `{new_tags['framing']}`",
            f"- Camera angle: `{old_tags['camera_angle']}` -> `{new_tags['camera_angle']}`",
            f"- Environment: `{old_tags['environment']}` -> `{new_tags['environment']}`",
            f"- Lighting: `{old_tags['lighting']}` -> `{new_tags['lighting']}`",
            f"- Mood: `{old_tags['mood']}` -> `{new_tags['mood']}`",
            f"- Composition: `{old_tags['composition']}` -> `{new_tags['composition']}`",
            f"- Description {older}: {old['visual']['description'].value}",
            f"- Description {newer}: {new['visual']['description'].value}",
            "",
        ])
    lines.insert(4, f"Tag sets changed for {changed} of {len(ids)} images.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Compared {len(ids)} images; tag sets changed for {changed}.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare ATLAS prompt runs")
    parser.add_argument("--output", type=Path, default=Path("output/vision_lab"))
    parser.add_argument("--older", default="vision-lab-v2")
    parser.add_argument("--newer", default="vision-lab-v3")
    parser.add_argument("--destination", type=Path, default=Path("output/vision_lab/PROMPT_COMPARISON.md"))
    args = parser.parse_args()
    compare(args.output, args.older, args.newer, args.destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
