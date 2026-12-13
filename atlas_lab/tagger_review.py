from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from .database import AtlasDatabase


def build(database: Path, destination: Path) -> None:
    db = AtlasDatabase(database)
    rows = [row for row in db.connection.execute("SELECT image_sha256, filename, path FROM images ORDER BY filename").fetchall() if Path(row["path"]).exists()]
    tag_rows = db.connection.execute("SELECT a.image_sha256, t.category, t.term_id FROM tags t JOIN analyses a ON a.id=t.analysis_id WHERE a.status='completed' AND a.model='ollama:qwen2.5vl:3b' AND a.prompt_version='vision-lab-v6'").fetchall()
    grouped: dict[str, dict[str, list[str]]] = {}
    for row in tag_rows:
        grouped.setdefault(row["image_sha256"], {}).setdefault(row["category"], []).append(row["term_id"])
    cards = []
    category_labels = {"shape_hierarchy": "Shape hierarchy", "major_key": "Overall key", "minor_key": "Image contrast", "face_contrast_ratio": "Face contrast ratio"}
    term_labels = {"clear": "Clear", "moderate": "Moderate", "unclear": "Unclear", "low": "Low", "medium": "Medium", "high": "High", "one-to-one": "1:1", "one-point-five-to-one": "1.5:1", "two-to-one": "2:1", "two-point-five-to-one": "2.5:1", "three-to-one": "3:1", "four-to-one": "4:1", "eight-to-one": "8:1", "sixteen-to-one": "16:1"}
    for row in rows:
        categories = grouped.get(row["image_sha256"], {})
        labels = {"shape_hierarchy": "Shape hierarchy", "major_key": "Overall key", "minor_key": "Image contrast", "face_contrast_ratio": "Face contrast ratio"}
        tags = "".join(f"<div><b>{html.escape(category_labels.get(category, category.replace('_', ' ').title()))}</b>: " + " ".join(f"<span>{html.escape(term_labels.get(tag, tag.replace('-', ' ').title()))}</span>" for tag in sorted(set(values))) + "</div>" for category, values in sorted(categories.items()))
        cards.append(f"<article data-index='{len(cards)}'><img src='../reference_images/{html.escape(row['filename'])}'><h2>{html.escape(row['filename'])}</h2><div class='tags'>{tags or '<em>No canonical tags</em>'}</div><label>Review status<select class='status'><option value='unreviewed'>Unreviewed</option><option value='approved'>Approved</option><option value='needs-correction'>Needs correction</option></select></label><textarea placeholder='Correction or approval note'></textarea></article>")
    payload = json.dumps([{"image_sha256": row["image_sha256"], "filename": row["filename"]} for row in rows], ensure_ascii=False).replace("</", "<\\/")
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Automatic Tagger Review</title><style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee}}header{{padding:20px;background:#20242a;border:1px solid #3b424d}}.actions{{display:flex;gap:10px;flex-wrap:wrap;margin-top:14px}}button{{padding:10px;background:#2c4b65;color:#fff;border:1px solid #58616d;cursor:pointer}}#status{{color:#a7ffcc}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px;margin-top:20px}}article{{background:#1b1e22;border:1px solid #343a43;padding:12px}}img{{width:100%;height:180px;object-fit:cover}}h2{{font-size:15px;word-break:break-word}}.tags{{line-height:2}}.tags span{{background:#303846;color:#cfe2ff;padding:4px 6px;margin:2px;border-radius:3px;font-size:12px}}textarea,select{{width:100%;box-sizing:border-box;background:#15171a;color:#fff;border:1px solid #58616d;margin-top:10px;padding:8px}}textarea{{height:55px}}</style><header><h1>HOS ATLAS — Automatic Tagger Review</h1><p>This is the core product checkpoint: inspect the generated canonical ATLAS tags and record corrections or approvals locally.</p><p>{len(rows)} images · {sum(len(values) for categories in grouped.values() for values in categories.values())} tag rows</p><div class='actions'><button id='save'>Save feedback</button><button id='export'>Export project JSON...</button><button id='download'>Download feedback JSON</button></div><p id='status'></p></header><main class='grid'>{''.join(cards)}</main><script>const items={payload},storageKey='atlas-tagger-feedback';const saved=JSON.parse(localStorage.getItem(storageKey)||'{{}}');const cards=[...document.querySelectorAll('article')];cards.forEach((card,i)=>{{const item=items[i],old=saved[item.image_sha256]||{{}};card.querySelector('.status').value=old.status||'unreviewed';card.querySelector('textarea').value=old.note||'';function save(){{saved[item.image_sha256]={{status:card.querySelector('.status').value,note:card.querySelector('textarea').value}};localStorage.setItem(storageKey,JSON.stringify(saved));update()}}card.querySelector('.status').addEventListener('change',save);card.querySelector('textarea').addEventListener('input',save)}});function output(){{return {{version:1,policy:'tagger-feedback',records:items.map(item=>({{...item,status:saved[item.image_sha256]?.status||'unreviewed',note:saved[item.image_sha256]?.note||''}}))}}}}function update(){{document.querySelector('#status').textContent=Object.values(saved).filter(x=>x&&(x.status!=='unreviewed'||x.note)).length+' reviewed images or feedback notes saved locally in this browser'}}document.querySelector('#save').onclick=async()=>{{localStorage.setItem(storageKey,JSON.stringify(saved));if(location.protocol==='http:'){{try{{const response=await fetch('/api/save-tagger-feedback',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(output())}});if(!response.ok)throw new Error('server returned '+response.status);document.querySelector('#status').textContent='Feedback saved to the project'}}catch(error){{document.querySelector('#status').textContent='Feedback saved locally; project server unavailable'}}}}else{{document.querySelector('#status').textContent='Feedback saved locally; use the local review launcher for direct project saving'}}}};document.querySelector('#download').onclick=()=>{{const blob=new Blob([JSON.stringify(output(),null,2)],{{type:'application/json'}});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='atlas_tagger_feedback.json';a.click();URL.revokeObjectURL(a.href)}};document.querySelector('#export').onclick=async()=>{{if(!window.showSaveFilePicker){{alert('This browser does not support project export. Use Download and choose a G: destination.');return}}const handle=await showSaveFilePicker({{suggestedName:'atlas_tagger_feedback.json',types:[{{description:'ATLAS tagger feedback',accept:{{'application/json':['.json']}}}}]}});const writable=await handle.createWritable();await writable.write(JSON.stringify(output(),null,2));await writable.close();document.querySelector('#status').textContent='Feedback exported to the selected project file'}};update();</script>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    db.close()
    print(f"Wrote {destination}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_TAGGER_REVIEW.html"))
    args = parser.parse_args()
    build(args.database, args.destination)


if __name__ == "__main__":
    main()
