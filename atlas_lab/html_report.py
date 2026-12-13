from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
from urllib.parse import quote


def text(value) -> str:
    if isinstance(value, list):
        return ", ".join(str(item) for item in value)
    return str(value or "")


def generate(source: Path, destination: Path) -> None:
    records = [json.loads(path.read_text(encoding="utf-8")) for path in sorted(source.glob("json/*.json"))]
    cards = []
    for record in records:
        image_path = Path(record["image_path"])
        relative_image = Path("..") / ".." / "reference_images" / image_path.name
        visual = record["visual"]
        rows = []
        for label in ("description", "subjects", "environment", "mood", "lighting", "shot_size", "camera_angle", "composition"):
            field = visual.get(label, {})
            rows.append(f"<tr><th>{html.escape(label.replace('_', ' '))}</th><td>{html.escape(text(field.get('value', '')))}</td></tr>")
        tag_html = "".join(
            f"<span class='tag'>{html.escape(category)}: {html.escape(', '.join(values) or 'unknown')}</span>"
            for category, values in record.get("tags", {}).items()
        )
        cards.append(
            "<article class='card'>"
            f"<img src='{quote(relative_image.as_posix())}' alt='{html.escape(image_path.name)}'>"
            "<div class='content'>"
            f"<h2>{html.escape(image_path.name)}</h2>"
            f"<p class='meta'>Model: {html.escape(record['model'])} · Inference: {record['processing_seconds']} seconds</p>"
            f"<div class='tags'>{tag_html}</div><table>{''.join(rows)}</table>"
            "<div class='review'>"
            f"<label>Overall score <select class='score' data-id='{html.escape(record['image_id'])}'><option value=''>Not reviewed</option><option value='0'>0 — wrong</option><option value='1'>1 — partly useful</option><option value='2'>2 — accurate</option></select></label>"
            f"<label>Hallucination <select class='hallucination' data-id='{html.escape(record['image_id'])}'><option value=''>Not reviewed</option><option value='no'>No</option><option value='yes'>Yes</option></select></label>"
            f"<label>Correction note<textarea class='correction' data-id='{html.escape(record['image_id'])}' placeholder='What should ATLAS change?'></textarea></label>"
            "</div>"
            "</div></article>"
        )
    document = """<!doctype html><html lang='en'><head><meta charset='utf-8'>
<title>HOS ATLAS Vision Lab Review</title>
<style>
body { font-family: Segoe UI, Arial, sans-serif; background: #151719; color: #e8e8e8; margin: 0; padding: 24px; }
h1 { font-size: 28px; margin: 0 0 8px; } .intro { color: #aeb4b8; margin-bottom: 24px; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(520px, 1fr)); gap: 20px; }
.card { background: #222629; border: 1px solid #3a4145; border-radius: 10px; overflow: hidden; box-shadow: 0 3px 12px #0005; }
.card img { display: block; width: 100%; height: 280px; object-fit: contain; background: #0d0e0f; }
.content { padding: 16px; } h2 { font-size: 17px; margin: 0 0 5px; } .meta { font-size: 12px; color: #9da5aa; }
.tags { display: flex; flex-wrap: wrap; gap: 6px; margin: 12px 0; } .tag { font-size: 12px; background: #304b57; color: #d9f1fb; border-radius: 12px; padding: 4px 8px; }
table { width: 100%; border-collapse: collapse; font-size: 13px; } th, td { border-top: 1px solid #394044; padding: 7px; text-align: left; vertical-align: top; } th { width: 120px; color: #aeb4b8; text-transform: capitalize; }
.review { border-top: 1px solid #394044; margin-top: 14px; padding-top: 12px; display: grid; gap: 8px; } label { display: grid; gap: 4px; font-size: 12px; color: #aeb4b8; } select, textarea { background: #151719; color: #e8e8e8; border: 1px solid #4a555b; border-radius: 4px; padding: 6px; } textarea { min-height: 45px; resize: vertical; }
.toolbar { position: sticky; top: 0; z-index: 3; background: #151719; padding: 10px 0 16px; } button { background: #5aa6c8; color: #071014; border: 0; border-radius: 5px; padding: 8px 12px; cursor: pointer; margin-right: 8px; }
</style></head><body><h1>HOS ATLAS — Vision Lab Review</h1>
<p class='intro'>Local review board · GENERATED_COUNT images · active baseline: Qwen2.5-VL 3B / vision-lab-v2 · initial human validation: very good, no hallucinations identified. Model output is inferred, not verified production metadata.</p>
<div class='toolbar'><button onclick='saveReview()'>Save review in browser</button><button onclick='clearReview()'>Clear review</button><span id='status'></span></div>
<div class='grid'>CARDS</div></body></html>"""
    script = """
<script>
const KEY = 'hos-atlas-vision-lab-review-v1';
function saveReview(){const data={}; document.querySelectorAll('[data-id]').forEach(e=>{data[e.dataset.id+':'+e.className]=e.value}); localStorage.setItem(KEY, JSON.stringify(data)); document.getElementById('status').textContent='Saved locally';}
function loadReview(){try{const data=JSON.parse(localStorage.getItem(KEY)||'{}'); document.querySelectorAll('[data-id]').forEach(e=>{e.value=data[e.dataset.id+':'+e.className]||''});}catch(e){}}
function clearReview(){localStorage.removeItem(KEY); document.querySelectorAll('[data-id]').forEach(e=>e.value=''); document.getElementById('status').textContent='Cleared';}
loadReview();
</script>
"""
    document = document.replace("</body></html>", script + "</body></html>")
    document = document.replace("GENERATED_COUNT", str(len(records))).replace("CARDS", "".join(cards))
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(document, encoding="utf-8")
    print(f"Wrote {destination}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a local HTML review board")
    parser.add_argument("--source", type=Path, default=Path("output/vision_lab"))
    parser.add_argument("--destination", type=Path, default=Path("output/vision_lab/ATLAS_REVIEW.html"))
    args = parser.parse_args()
    generate(args.source, args.destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
