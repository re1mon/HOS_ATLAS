from __future__ import annotations

import argparse
import html
import json
from pathlib import Path


def build(source: Path, destination: Path) -> None:
    data = json.loads(source.read_text(encoding="utf-8"))
    cards = []
    for item in data["records"]:
        tonal = item["tonal_tags"]
        vision = tonal.get("vision_prediction", {})
        pixel = tonal.get("pixel_prediction") or {}
        disagreements = item.get("disagreements", [])
        status = "Needs review" if disagreements else "Aligned policy"
        status_class = "warn" if disagreements else "ok"
        cards.append(
            f"<article><img src='../reference_images/{html.escape(item['filename'])}'><h2>{html.escape(item['filename'])}</h2>"
            f"<p class='{status_class}'><strong>{status}</strong></p>"
            f"<p><b>Tonal source:</b> {html.escape(tonal['source'])}<br>"
            f"<b>Selected:</b> {html.escape(pixel.get('major', '?') if tonal['source'] == 'pixel_classifier' else 'calibrated label')} overall key / "
            f"{html.escape(pixel.get('minor', '?') if tonal['source'] == 'pixel_classifier' else 'calibrated label')} image contrast<br>"
            f"<b>Pixel candidate:</b> {html.escape(pixel.get('major', '?'))} / {html.escape(pixel.get('minor', '?'))}<br>"
            f"<b>Vision candidate:</b> {html.escape(str(vision.get('overall_key') or 'not supplied'))} / {html.escape(str(vision.get('image_contrast') or 'not supplied'))}<br>"
            f"<b>Face contrast ratio:</b> {html.escape(item['face_contrast_ratio']['source'])}</p></article>"
        )
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Hybrid Tagging Review</title>
<style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee;line-height:1.4}}header{{padding:20px;background:#20242a;border:1px solid #3b424d}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px;margin-top:20px}}article{{background:#1b1e22;border:1px solid #343a43;padding:12px}}img{{width:100%;height:180px;object-fit:cover}}h2{{font-size:15px;word-break:break-word}}.ok{{color:#a7ffcc}}.warn{{color:#ffd27d}}small{{color:#a7b3c2}}</style>
<header><h1>HOS ATLAS — Hybrid Tagging Review</h1><p>Semantic tags come from the vision model. Overall key and Image contrast use the approved calibration or calibrated pixel classifier. Face Contrast ratio uses face-side measurement when available.</p><p><small>Policy: {html.escape(data.get('policy', 'unknown'))} · {len(cards)} records</small></p></header><main class='grid'>{''.join(cards)}</main>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    print(f"Wrote {destination}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=Path("output/atlas_tag_provenance.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_HYBRID_TAGGING_REVIEW.html"))
    args = parser.parse_args()
    build(args.source, args.destination)


if __name__ == "__main__":
    main()
