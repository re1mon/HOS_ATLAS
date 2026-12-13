from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from .database import AtlasDatabase


def build(database: Path, provenance_path: Path, destination: Path) -> None:
    db = AtlasDatabase(database)
    rows = db.connection.execute("SELECT image_sha256, filename, path, result_json FROM images JOIN analyses USING(image_sha256) WHERE analyses.status='completed' ORDER BY filename").fetchall()
    provenance = {item["image_sha256"]: item for item in json.loads(provenance_path.read_text(encoding="utf-8"))["records"]} if provenance_path.exists() else {}
    cards = []
    internal_conflicts = 0
    queue_items = []
    for row in rows:
        record = json.loads(row["result_json"])
        shape = record.get("visual", {}).get("shape_hierarchy", {})
        confidence = shape.get("confidence") if isinstance(shape, dict) else None
        value = shape.get("value") if isinstance(shape, dict) else ""
        item = provenance.get(row["image_sha256"], {})
        disagreements = item.get("disagreements", [])
        reasons = []
        if not value:
            reasons.append("missing shape hierarchy")
        elif confidence is not None and confidence < 0.7:
            reasons.append(f"shape confidence {confidence:.2f}")
        if disagreements:
            internal_conflicts += 1
        if not reasons:
            continue
        index = len(queue_items)
        queue_items.append({"image_sha256": row["image_sha256"], "filename": row["filename"], "current_shape_hierarchy": value or "", "reasons": reasons})
        options = "<option value=''>No correction</option>" + "".join(f"<option value='{term}' {'selected' if term == str(value).lower() else ''}>{term.title()}</option>" for term in ("clear", "moderate", "unclear"))
        cards.append(f"<article data-index='{index}'><img src='../reference_images/{html.escape(row['filename'])}'><h2>{html.escape(row['filename'])}</h2><p class='warn'><strong>Review needed</strong></p><p><b>Shape hierarchy:</b> {html.escape(str(value) or 'no claim')}<br><b>Confidence:</b> {html.escape(str(confidence) if confidence is not None else 'not supplied')}<br><b>Reason:</b> {html.escape('; '.join(reasons))}</p><label>Shape hierarchy correction<select class='correction'>{options}</select></label><label>Correction note</label><textarea placeholder='Correction or review note'></textarea></article>")
    payload = json.dumps(queue_items, ensure_ascii=False).replace("</", "<\\/")
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Automatic Review Queue</title>
<style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee;line-height:1.4}}header{{padding:20px;background:#20242a;border:1px solid #3b424d}}.actions{{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}}button{{padding:10px;background:#2c4b65;color:#fff;border:1px solid #58616d;cursor:pointer}}#status{{color:#a7ffcc}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px;margin-top:20px}}article{{background:#1b1e22;border:1px solid #343a43;padding:12px}}img{{width:100%;height:180px;object-fit:cover}}h2{{font-size:15px;word-break:break-word}}.warn{{color:#ffd27d}}textarea{{width:100%;height:55px;box-sizing:border-box;background:#15171a;color:#fff;border:1px solid #58616d;padding:8px}}</style>
<header><h1>HOS ATLAS — Automatic Review Queue</h1><p>This queue contains only uncertain user-facing tags. Internal method disagreements remain tracked automatically and do not interrupt your review.</p><p>{len(cards)} references require review · {internal_conflicts} internal method conflicts tracked</p><div class='actions'><button id='save'>Save corrections to project...</button><button id='download'>Download corrections JSON</button></div><p id='status'></p></header><main class='grid'>{''.join(cards) or '<p>No review items.</p>'}</main>
<script>const items={payload},storageKey='atlas-review-corrections';const saved=JSON.parse(localStorage.getItem(storageKey)||'{{}}');const cards=[...document.querySelectorAll('article')];cards.forEach((card,i)=>{{const item=items[i],old=saved[item.image_sha256]||{{}};card.querySelector('.correction').value=old.correction||'';card.querySelector('textarea').value=old.note||'';function save(){{saved[item.image_sha256]={{correction:card.querySelector('.correction').value,note:card.querySelector('textarea').value}};localStorage.setItem(storageKey,JSON.stringify(saved));update()}}card.querySelector('.correction').addEventListener('change',save);card.querySelector('textarea').addEventListener('input',save)}});function output(){{return {{version:1,policy:'manual-review-corrections',records:items.map(item=>({{...item,correction:saved[item.image_sha256]?.correction||'',correction_note:saved[item.image_sha256]?.note||''}}))}}}}function update(){{document.querySelector('#status').textContent=Object.values(saved).filter(x=>x&&((x.correction)||x.note)).length+' corrections or notes saved locally in this browser'}}document.querySelector('#download').onclick=()=>{{const blob=new Blob([JSON.stringify(output(),null,2)],{{type:'application/json'}});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='atlas_review_corrections.json';a.click();URL.revokeObjectURL(a.href)}};document.querySelector('#save').onclick=async()=>{{if(!window.showSaveFilePicker){{alert('This browser does not support project-safe saving. Use Download and choose a G: destination.');return}}const handle=await showSaveFilePicker({{suggestedName:'atlas_review_corrections.json',types:[{{description:'ATLAS review corrections',accept:{{'application/json':['.json']}}}}]}});const writable=await handle.createWritable();await writable.write(JSON.stringify(output(),null,2));await writable.close();document.querySelector('#status').textContent='Corrections saved to the selected project file'}};update();</script>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    db.close()
    print(f"Wrote {destination} with {len(cards)} review items")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--provenance", type=Path, default=Path("output/atlas_tag_provenance.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_AUTOMATIC_REVIEW_QUEUE.html"))
    args = parser.parse_args()
    build(args.database, args.provenance, args.destination)


if __name__ == "__main__":
    main()
