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
    calibration_records = json.loads(calibration.read_text(encoding="utf-8"))["records"]
    pixel_model = train(calibration_records)
    rows = []
    for path in sorted((model_folder / "json").glob("*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        match = next(item for item in calibration_records if item["image_sha256"] == record["image_sha256"])
        pixel = classify(pixel_model, Path("reference_images") / match["filename"], match["image_sha256"])
        ai_major, ai_minor = value(record, "major_key"), value(record, "minor_key")
        manual = match["calibration"]
        rows.append({"filename": match["filename"], "image": "../reference_images/" + match["filename"], "manual": manual, "pixel": pixel, "ai_major": ai_major or "unknown", "ai_minor": ai_minor or "unknown", "ai_confidence": record.get("visual", {}).get("major_key", {}).get("confidence")})
    pixel_key = sum(row["pixel"]["major"] == row["manual"]["major"] for row in rows)
    pixel_contrast = sum(row["pixel"]["minor"] == row["manual"]["minor"] for row in rows)
    ai_key = sum(row["ai_major"] == row["manual"]["major"] for row in rows)
    ai_contrast = sum(row["ai_minor"] == row["manual"]["minor"] for row in rows)
    cards = "".join(f"<article><img src='{html.escape(row['image'])}'><h2>{html.escape(row['filename'])}</h2><table><tr><th>Method</th><th>Overall key</th><th>Image contrast</th></tr><tr><td>Human calibration</td><td>{html.escape(row['manual']['major'])}</td><td>{html.escape(row['manual']['minor'])}</td></tr><tr><td>Pixel classifier</td><td>{html.escape(row['pixel']['major'])}</td><td>{html.escape(row['pixel']['minor'])}</td></tr><tr><td>Vision model v4</td><td>{html.escape(row['ai_major'])}</td><td>{html.escape(row['ai_minor'])}</td></tr></table><p>AI confidence: {html.escape(str(row['ai_confidence']))}</p></article>" for row in rows)
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Key Method Comparison</title><style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee}}header{{padding:20px;background:#20242a;border:1px solid #3b424d;line-height:1.45}}.explain,.score{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin:16px 0}}.explain div,.score div{{background:#292f37;border:1px solid #46515e;padding:12px}}.score strong{{font-size:20px;color:#a7ffcc}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:16px;margin-top:20px}}article{{background:#1b1e22;border:1px solid #343a43;padding:12px}}img{{width:100%;height:180px;object-fit:cover}}h2{{font-size:15px;word-break:break-word}}table{{width:100%;border-collapse:collapse;font-size:13px}}td,th{{border:1px solid #424852;padding:6px;text-align:left}}th{{color:#a7b3c2}}p{{color:#a7b3c2}}.note{{color:#d8e2ec}}</style><header><h1>HOS ATLAS — Key Method Comparison</h1><p class='note'>This is one tagging task measured three ways. The methods are not three different categories.</p><div class='explain'><div><strong>Overall key</strong><br>Where most of the image values live: mostly dark, middle, or light.</div><div><strong>Image contrast</strong><br>How far apart the dark and light values are: low, medium, or high.</div><div><strong>Methods</strong><br>Human calibration is the reference. Pixel classifier and vision model v4 are automatic candidates checked against it.</div></div><div class='score'><div><strong>{pixel_key}/{len(rows)}</strong><br>Pixel classifier — Overall key agreement</div><div><strong>{pixel_contrast}/{len(rows)}</strong><br>Pixel classifier — Image contrast agreement</div><div><strong>{ai_key}/{len(rows)}</strong><br>Vision model — Overall key agreement</div><div><strong>{ai_contrast}/{len(rows)}</strong><br>Vision model — Image contrast agreement</div></div><p>{len(rows)} references compared.</p></header><main class='grid'>{cards}</main>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    print(f"Wrote {destination}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--calibration", type=Path, default=Path("config/atlas_key_calibration.json"))
    parser.add_argument("--model-folder", type=Path, default=Path("output/vision_lab_v4"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_KEY_METHOD_COMPARISON.html"))
    args = parser.parse_args()
    build(args.calibration, args.model_folder, args.destination)


if __name__ == "__main__":
    main()
