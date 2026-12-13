from __future__ import annotations

import argparse
import html
import json
from pathlib import Path


def build(technical_index: Path, destination: Path, overlay_dir: Path) -> None:
    import cv2

    data = json.loads(technical_index.read_text(encoding="utf-8"))
    cards = []
    overlay_dir.mkdir(parents=True, exist_ok=True)
    for item in data["items"]:
        face = item["technical"]["face_lighting"]
        if face.get("status") != "measured":
            continue
        source = Path(item["path"])
        image = cv2.imread(str(source))
        x, y, width, height = face["face_bbox"]
        cv2.rectangle(image, (x, y), (x + width, y + height), (0, 220, 255), 3)
        cv2.line(image, (x + width // 2, y), (x + width // 2, y + height), (255, 80, 80), 3)
        output = overlay_dir / f"{source.stem}_face_overlay.jpg"
        cv2.imwrite(str(output), image)
        cards.append(f"<article><img src='face_overlays/{html.escape(output.name)}'><h2>{html.escape(item['filename'])}</h2><p>Face contrast ratio: <b>{face['production_ratio']}</b> estimated<br>Measured: {face['ratio']}:1 · {face['stops']} stops<br>Light side: {html.escape(face['brighter_side'])}<br>Left luminance: {face['left_mean_luminance']}<br>Right luminance: {face['right_mean_luminance']}</p><small>Yellow box = detected face; red line = light/shadow split.</small></article>")
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Face Lighting Review</title><style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee}}header{{padding:20px;background:#20242a;border:1px solid #3b424d}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px;margin-top:20px}}article{{background:#1b1e22;border:1px solid #343a43;padding:12px}}img{{width:100%;height:220px;object-fit:contain;background:#090a0b}}h2{{font-size:15px;word-break:break-word}}small{{color:#a7b3c2}}</style><header><h1>HOS ATLAS — Face Lighting Validation</h1><p>Detector overlays are derived copies. Original reference images remain untouched.</p><p>{len(cards)} face detections available for visual validation.</p></header><main class='grid'>{''.join(cards) or '<p>No measured face detections.</p>'}</main>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    print(f"Wrote {destination} with {len(cards)} detections")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--technical", type=Path, default=Path("output/atlas_technical_index.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_FACE_LIGHTING_REVIEW.html"))
    parser.add_argument("--overlay-dir", type=Path, default=Path("output/face_overlays"))
    args = parser.parse_args()
    build(args.technical, args.destination, args.overlay_dir)


if __name__ == "__main__":
    main()
