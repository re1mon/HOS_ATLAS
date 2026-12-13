from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from .database import AtlasDatabase


def build(database: Path, destination: Path) -> None:
    db = AtlasDatabase(database)
    rows = [row for row in db.connection.execute("SELECT image_sha256, filename, path FROM images ORDER BY filename").fetchall() if Path(row["path"]).exists()]
    tag_rows = db.connection.execute("SELECT a.image_sha256, t.category, t.term_id FROM tags t JOIN analyses a ON a.id=t.analysis_id WHERE a.status='completed' AND a.model='ollama:qwen2.5vl:3b' AND a.prompt_version='vision-lab-v6' ORDER BY t.category, t.term_id").fetchall()
    grouped: dict[str, dict[str, list[str]]] = {}
    for row in tag_rows:
        grouped.setdefault(row["image_sha256"], {}).setdefault(row["category"], []).append(row["term_id"])
    cards = []
    items = []
    category_labels = {"shape_hierarchy": "Shape hierarchy", "major_key": "Overall key", "minor_key": "Image contrast", "face_contrast_ratio": "Face contrast ratio"}
    term_labels = {"clear": "Clear", "moderate": "Moderate", "unclear": "Unclear", "low": "Low", "medium": "Medium", "high": "High", "one-to-one": "1:1", "one-point-five-to-one": "1.5:1", "two-to-one": "2:1", "two-point-five-to-one": "2.5:1", "three-to-one": "3:1", "four-to-one": "4:1", "eight-to-one": "8:1", "sixteen-to-one": "16:1"}
    for i, row in enumerate(rows):
        tags = [{"category": category, "term": term} for category, values in sorted(grouped.get(row["image_sha256"], {}).items()) for term in sorted(set(values))]
        items.append({"image_sha256": row["image_sha256"], "filename": row["filename"], "tags": tags})
        chips = "".join(f"<button class='tag' data-tag='{html.escape(category + ':' + term)}'>{html.escape(category_labels.get(category, category.replace('_', ' ').title()))}: {html.escape(term_labels.get(term, term.replace('-', ' ').title()))}</button>" for category, values in sorted(grouped.get(row["image_sha256"], {}).items()) for term in sorted(set(values)))
        cards.append(f"<article data-index='{i}'><img src='../reference_images/{html.escape(row['filename'])}'><h2>{html.escape(row['filename'])}</h2><p class='hint'>Click a tag to mark it rejected.</p><div class='tags'>{chips}</div><input class='add' placeholder='Correction tag (canonical term)'><textarea placeholder='Review note'></textarea></article>")
    payload = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Tag Validation</title><style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee}}header{{padding:20px;background:#20242a;border:1px solid #3b424d}}.actions{{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}}button.export{{padding:9px;background:#2c4b65;color:#fff;border:1px solid #58616d;cursor:pointer}}#summary{{color:#a7ffcc}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px;margin-top:20px}}article{{background:#1b1e22;border:1px solid #343a43;padding:12px}}img{{width:100%;height:180px;object-fit:cover}}h2{{font-size:15px;word-break:break-word}}.tag{{background:#303846;color:#cfe2ff;padding:6px;margin:3px;border:1px solid #58616d;border-radius:3px;cursor:pointer}}.tag.rejected{{background:#5b2b2b;color:#ffb4a8;text-decoration:line-through}}input,textarea{{width:100%;box-sizing:border-box;padding:9px;background:#15171a;color:#fff;border:1px solid #58616d;margin-top:8px}}textarea{{height:55px}}.hint{{color:#a7b3c2;font-size:13px}}</style><header><h1>HOS ATLAS — Tag Validation</h1><p>Approve or reject the automatic tags. Rejected tags and corrections are kept as a review artifact and are not applied automatically.</p><div class='actions'><button class='export' id='save'>Save review</button><button class='export' id='export'>Download review JSON</button></div><p id='summary'></p></header><main class='grid'>{''.join(cards)}</main><script>const items={payload};const key='atlas-tag-validation';const state=JSON.parse(localStorage.getItem(key)||'{{}}');const cards=[...document.querySelectorAll('article')];cards.forEach((card,i)=>{{const item=items[i];const saved=state[item.image_sha256]||{{rejected:[],added:[],note:''}};card.querySelectorAll('.tag').forEach(button=>{{const id=button.dataset.tag;if(saved.rejected.includes(id))button.classList.add('rejected');button.onclick=()=>{{button.classList.toggle('rejected');if(button.classList.contains('rejected')){{if(!saved.rejected.includes(id))saved.rejected.push(id)}}else{{saved.rejected=saved.rejected.filter(x=>x!==id)}};save()}}}});card.querySelector('.add').value=saved.added.join(', ');card.querySelector('textarea').value=saved.note;function save(){{saved.added=card.querySelector('.add').value.split(',').map(x=>x.trim()).filter(Boolean);saved.note=card.querySelector('textarea').value;state[item.image_sha256]=saved;localStorage.setItem(key,JSON.stringify(state));update()}}card.querySelector('.add').addEventListener('input',save);card.querySelector('textarea').addEventListener('input',save)}});function output(){{return {{version:1,records:items.map(item=>({{...item,review:state[item.image_sha256]||{{rejected:[],added:[],note:''}}}}))}}}}function update(){{document.querySelector('#summary').textContent=Object.keys(state).length+' images reviewed or edited'}}document.querySelector('#save').onclick=async()=>{{localStorage.setItem(key,JSON.stringify(state));if(location.protocol==='http:'){{try{{const response=await fetch('/api/save-tag-validation',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(output())}});if(!response.ok)throw new Error();document.querySelector('#summary').textContent='Review saved to the project'}}catch(error){{document.querySelector('#summary').textContent='Review saved locally; project server unavailable'}}}}else{{document.querySelector('#summary').textContent='Review saved locally; use the local review launcher for direct project saving'}}}};document.querySelector('#export').onclick=()=>{{const blob=new Blob([JSON.stringify(output(),null,2)],{{type:'application/json'}});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='atlas_tag_review.json';a.click();URL.revokeObjectURL(a.href)}};update();</script>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    db.close()
    print(f"Wrote {destination} with {len(rows)} images")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_TAG_VALIDATION.html"))
    args = parser.parse_args()
    build(args.database, args.destination)


if __name__ == "__main__":
    main()
