from __future__ import annotations

import argparse
import html
import json
from pathlib import Path


def build(technical_index: Path, destination: Path) -> None:
    data = json.loads(technical_index.read_text(encoding="utf-8"))
    items = [item for item in data["items"] if item["technical"]["face_lighting"].get("status") == "measured"]
    payload = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    options = "".join(f"<option>{value}:1</option>" for value in ("1", "1.5", "2", "2.5", "3", "4", "8", "16"))
    cards = "".join(f"<article data-i='{i}'><img src='face_overlays/{html.escape(Path(item['filename']).stem)}_face_overlay.jpg'><h2>{html.escape(item['filename'])}</h2><p class='machine'></p><label>Review <select class='decision'><option>unreviewed</option><option>correct</option><option>incorrect</option><option>not-applicable</option></select></label><label>Face contrast ratio <select class='ratio'>{options}</select></label><textarea placeholder='Correction note'></textarea></article>" for i, item in enumerate(items))
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Face Contrast Ratio Review</title><style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee}}header{{padding:20px;background:#20242a;border:1px solid #3b424d}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:16px;margin-top:20px}}article{{background:#1b1e22;border:1px solid #343a43;padding:12px}}img{{width:100%;height:220px;object-fit:contain;background:#090a0b}}h2{{font-size:15px;word-break:break-word}}label{{display:block;margin:10px 0}}select,textarea{{width:100%;box-sizing:border-box;padding:8px;background:#15171a;color:#fff;border:1px solid #58616d}}textarea{{height:70px}}.saved{{color:#a7ffcc}}</style><header><h1>HOS ATLAS — Face Contrast Ratio Review</h1><p>Review the detector, then choose the production-style contrast ratio between the face light side and shadow side. Notes are stored only in this browser.</p><p id='summary'></p></header><main class='grid'>{cards}</main><script>const items={payload};const key='atlas-face-ratio-review';const saved=JSON.parse(localStorage.getItem(key)||'{{}}');const cards=[...document.querySelectorAll('article')];cards.forEach((card,i)=>{{const f=items[i].technical.face_lighting;card.querySelector('.machine').textContent='Detected face contrast: '+f.production_ratio+' estimated ('+f.ratio+':1, '+f.stops+' stops; '+f.brighter_side+' brighter)';const state=saved[items[i].filename]||{{decision:'unreviewed',ratio:f.production_ratio,note:''}};card.querySelector('.decision').value=state.decision;card.querySelector('.ratio').value=state.ratio;card.querySelector('textarea').value=state.note;function save(){{saved[items[i].filename]={{decision:card.querySelector('.decision').value,ratio:card.querySelector('.ratio').value,note:card.querySelector('textarea').value}};localStorage.setItem(key,JSON.stringify(saved));update()}}card.querySelector('.decision').addEventListener('change',save);card.querySelector('.ratio').addEventListener('change',save);card.querySelector('textarea').addEventListener('input',save)}});function update(){{const reviewed=Object.values(saved).filter(x=>x.decision&&x.decision!=='unreviewed').length;document.querySelector('#summary').textContent=reviewed+' of '+items.length+' detections reviewed';}}update();</script>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    print(f"Wrote {destination} with {len(items)} review cards")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--technical", type=Path, default=Path("output/atlas_technical_index.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_FACE_RATIO_REVIEW.html"))
    args = parser.parse_args()
    build(args.technical, args.destination)


if __name__ == "__main__":
    main()
