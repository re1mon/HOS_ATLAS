from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from .database import AtlasDatabase


def build(database: Path, technical_index: Path, destination: Path) -> None:
    db = AtlasDatabase(database)
    rows = db.connection.execute("SELECT image_sha256, filename FROM images ORDER BY filename").fetchall()
    tag_rows = db.connection.execute("SELECT a.image_sha256, t.category, t.term_id FROM tags t JOIN analyses a ON a.id=t.analysis_id WHERE a.status='completed' AND t.category IN ('major_key','minor_key')").fetchall()
    current: dict[str, dict[str, str]] = {}
    for row in tag_rows:
        current.setdefault(row["image_sha256"], {})[row["category"]] = row["term_id"]
    tech = {row["filename"]: row["technical"] for row in json.loads(technical_index.read_text(encoding="utf-8"))["items"]}
    options = "<option>low</option><option>medium</option><option>high</option>"
    cards = []
    items = []
    for i, row in enumerate(rows):
        metrics = tech[row["filename"]]
        labels = current.get(row["image_sha256"], {})
        items.append({"image_sha256": row["image_sha256"], "filename": row["filename"], "current_major": labels.get("major_key", "medium"), "current_minor": labels.get("minor_key", "medium"), "brightness": metrics.get("brightness"), "contrast": metrics.get("contrast")})
        cards.append(f"<article data-index='{i}'><img src='../reference_images/{html.escape(row['filename'])}'><h2>{html.escape(row['filename'])}</h2><p>Current: {html.escape(labels.get('major_key','?'))} overall key / {html.escape(labels.get('minor_key','?'))} image contrast<br>Measured brightness: {metrics.get('brightness')} · tonal spread: {metrics.get('contrast')}</p><label>Overall key <select class='major'>{options}</select></label><label>Image contrast <select class='minor'>{options}</select></label><textarea placeholder='Calibration note'></textarea></article>")
    payload = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Key Calibration</title><style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee}}header{{padding:20px;background:#20242a;border:1px solid #3b424d}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px;margin-top:20px}}article{{background:#1b1e22;border:1px solid #343a43;padding:12px}}img{{width:100%;height:180px;object-fit:cover}}h2{{font-size:15px;word-break:break-word}}label{{display:block;margin:10px 0}}select,textarea{{width:100%;box-sizing:border-box;padding:8px;background:#15171a;color:#fff;border:1px solid #58616d}}textarea{{height:55px}}button{{padding:10px;background:#2c4b65;color:#fff;border:1px solid #58616d;cursor:pointer}}#summary{{color:#a7ffcc}}</style><header><h1>HOS ATLAS — Overall Key / Image Contrast Calibration</h1><p>Set two independent labels: <strong>Overall key</strong> describes whether most of the image is dark, middle, or light. <strong>Image contrast</strong> describes the separation between dark and light values.</p><button id='export'>Export calibration JSON</button><p id='summary'></p></header><main class='grid'>{''.join(cards)}</main><script>const items={payload};const key='atlas-key-calibration';const saved=JSON.parse(localStorage.getItem(key)||'{{}}');const cards=[...document.querySelectorAll('article')];cards.forEach((card,i)=>{{const item=items[i];const state=saved[item.image_sha256]||{{major:item.current_major,minor:item.current_minor,note:''}};card.querySelector('.major').value=state.major;card.querySelector('.minor').value=state.minor;card.querySelector('textarea').value=state.note;function save(){{saved[item.image_sha256]={{major:card.querySelector('.major').value,minor:card.querySelector('.minor').value,note:card.querySelector('textarea').value}};localStorage.setItem(key,JSON.stringify(saved));update()}}card.querySelector('.major').addEventListener('change',save);card.querySelector('.minor').addEventListener('change',save);card.querySelector('textarea').addEventListener('input',save)}});function update(){{document.querySelector('#summary').textContent=Object.keys(saved).length+' of '+items.length+' images calibrated'}}document.querySelector('#export').onclick=()=>{{const out=items.map(x=>({{...x,calibration:saved[x.image_sha256]||{{major:x.current_major,minor:x.current_minor,note:''}}}}));const blob=new Blob([JSON.stringify({{version:1,records:out}},null,2)],{{type:'application/json'}});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='atlas_key_calibration.json';a.click();URL.revokeObjectURL(a.href)}};update();</script>"""
    page = page.replace("<button id='export'>Export calibration JSON</button>", "<button id='save'>Save calibration to project...</button><button id='export'>Download calibration JSON</button>")
    save_script = "document.querySelector('#save').onclick=async()=>{if(!window.showSaveFilePicker){alert('This browser does not support project-safe saving. Use the download only if you can choose a G: destination.');return}const out=items.map(x=>({...x,calibration:saved[x.image_sha256]||{major:x.current_major,minor:x.current_minor,note:''}}));const handle=await showSaveFilePicker({suggestedName:'atlas_key_calibration.json',types:[{description:'ATLAS calibration JSON',accept:{'application/json':['.json']}}]});const writable=await handle.createWritable();await writable.write(JSON.stringify({version:1,records:out},null,2));await writable.close();document.querySelector('#summary').textContent='Calibration saved to the selected project file';};"
    page = page.replace("update();</script>", "update();" + save_script + "</script>")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    db.close()
    print(f"Wrote {destination} with {len(rows)} calibration cards")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--technical", type=Path, default=Path("output/atlas_technical_index.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_KEY_CALIBRATION.html"))
    args = parser.parse_args()
    build(args.database, args.technical, args.destination)


if __name__ == "__main__":
    main()
