from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from .key_classifier import classify, train


def value(record: dict, key: str) -> str:
    field = record.get("visual", {}).get(key, {})
    raw = field.get("value", "") if isinstance(field, dict) else field
    return str(raw).lower().strip()


def build(calibration: Path, model_folder: Path, destination: Path) -> None:
    records = json.loads(calibration.read_text(encoding="utf-8"))["records"]
    pixel_model = train(records)
    pixel_key = pixel_contrast = ai_key = ai_contrast = 0
    total = 0
    for path in sorted((model_folder / "json").glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        reference = next(item for item in records if item["image_sha256"] == record["image_sha256"])
        pixel = classify(pixel_model, Path("reference_images") / reference["filename"], reference["image_sha256"])
        ai_key += value(record, "major_key") == reference["calibration"]["major"]
        ai_contrast += value(record, "minor_key") == reference["calibration"]["minor"]
        pixel_key += pixel["major"] == reference["calibration"]["major"]
        pixel_contrast += pixel["minor"] == reference["calibration"]["minor"]
        total += 1
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Key Tagging Decision</title>
<style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee;line-height:1.45}}header,.panel{{padding:20px;background:#20242a;border:1px solid #3b424d;margin-bottom:16px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}}.card{{background:#1b1e22;border:1px solid #343a43;padding:16px}}.good{{color:#a7ffcc}}.muted{{color:#a7b3c2}}h2{{margin-top:0;font-size:18px}}</style>
<header><h1>HOS ATLAS — Key Tagging Decision Checkpoint</h1><p>This page proposes how the three methods should cooperate inside the automatic tagging system. It does not change the live database or tagging pipeline.</p><p class='muted'>{total} calibrated references compared.</p></header>
<section class='panel'><h2>Proposed division of responsibility</h2><div class='grid'><div class='card'><h2>Vision model</h2><p>Use for semantic and cinematic interpretation: subjects, environment, mood, framing, lens impression, depth of field, composition, materials, and optical effects.</p></div><div class='card'><h2>Pixel analysis</h2><p>Use for measurable tonal tags: <strong>Overall key</strong> and <strong>Image contrast</strong>. It is currently the stronger baseline on this calibration set.</p></div><div class='card'><h2>Face analysis</h2><p>Use the face detector and face-side luminance measurement for the separate production-style <strong>Contrast ratio</strong> tag.</p></div></div></section>
<section class='panel'><h2>Current evidence against your calibration</h2><div class='grid'><div class='card'><h2 class='good'>Pixel baseline</h2><p><strong>{pixel_key}/{total}</strong> Overall key agreement</p><p><strong>{pixel_contrast}/{total}</strong> Image contrast agreement</p></div><div class='card'><h2>Vision model v4</h2><p><strong>{ai_key}/{total}</strong> Overall key agreement</p><p><strong>{ai_contrast}/{total}</strong> Image contrast agreement</p></div></div><p class='muted'>These are baseline measurements on a small, hand-calibrated set—not a general accuracy claim.</p></section>
<section class='panel'><h2>Validation question</h2><p>Should ATLAS use this hybrid policy for the next implementation step: vision model for descriptive tags, pixel analysis for Overall key / Image contrast, and the face-specific measurement for Contrast ratio?</p></section>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    print(f"Wrote {destination}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--calibration", type=Path, default=Path("config/atlas_key_calibration.json"))
    parser.add_argument("--model-folder", type=Path, default=Path("output/vision_lab_v4"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_KEY_TAGGING_DECISION.html"))
    args = parser.parse_args()
    build(args.calibration, args.model_folder, args.destination)


if __name__ == "__main__":
    main()
