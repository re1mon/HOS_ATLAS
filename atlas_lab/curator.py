from __future__ import annotations

import argparse
import json
from pathlib import Path


def build(index_path: Path, destination: Path) -> None:
    items = json.loads(index_path.read_text(encoding="utf-8"))["items"]
    payload = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Curator</title>
    <style>body{{font:15px system-ui;margin:0;background:#101214;color:#eee}}header{{padding:22px 30px;background:#20242a;border-bottom:1px solid #3b424d;position:sticky;top:0;z-index:2}}h1{{margin:0 0 6px}}.controls{{display:flex;gap:10px;flex-wrap:wrap;margin-top:16px}}input,button{{padding:10px;background:#15171a;color:#fff;border:1px solid #58616d;font-size:14px}}button{{cursor:pointer;background:#2c4b65}}main{{padding:24px 30px;display:grid;grid-template-columns:1fr 280px;gap:24px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px}}article{{background:#1b1e22;border:2px solid #343a43;padding:9px;cursor:pointer}}article.selected{{border-color:#8fc7ff;background:#202c38}}img{{width:100%;height:145px;object-fit:cover}}h2{{font-size:14px;word-break:break-word}}.tag{{display:inline-block;background:#303846;color:#cfe2ff;padding:3px 6px;margin:2px;border-radius:3px;font-size:11px}}aside{{background:#1b1e22;border:1px solid #343a43;padding:16px;height:max-content;position:sticky;top:150px}}#board{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:12px}}#board img{{height:80px}}small{{color:#a7b3c2}}</style>
    <header><h1>HOS ATLAS — Curator</h1><p>Select references to assemble a local creative board. Selection is stored only in this browser.</p><div class='controls'><input id='q' placeholder='Filter references'><button id='clear'>Clear selection</button><button id='export'>Export selection JSON</button></div></header><main><div><p id='count'></p><div id='grid' class='grid'></div></div><aside><h2>Selected board</h2><p id='selectedCount'>0 references</p><div id='board'></div></aside></main>
    <script>const items={payload};const q=document.querySelector('#q'),grid=document.querySelector('#grid'),count=document.querySelector('#count'),board=document.querySelector('#board'),selectedCount=document.querySelector('#selectedCount');let selected=new Set(JSON.parse(localStorage.getItem('atlas-curator-selection')||'[]'));function esc(s){{return String(s).replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]))}}function render(){{const term=q.value.toLowerCase();const rows=items.filter(x=>!term||x.filename.toLowerCase().includes(term)||x.tags.some(t=>t.includes(term)));count.textContent=rows.length+' references shown';grid.innerHTML=rows.map(x=>'<article class="'+(selected.has(x.image_sha256)?'selected':'')+'" data-id="'+x.image_sha256+'"><img src="'+esc(x.relative_image)+'"><h2>'+esc(x.filename)+'</h2><div>'+x.tags.map(t=>'<span class="tag">'+esc(t)+'</span>').join('')+'</div></article>').join('');document.querySelectorAll('article').forEach(a=>a.addEventListener('click',()=>{{const id=a.dataset.id;if(selected.has(id))selected.delete(id);else selected.add(id);save();render()}}));renderBoard()}}function save(){{localStorage.setItem('atlas-curator-selection',JSON.stringify([...selected]))}}function renderBoard(){{const chosen=items.filter(x=>selected.has(x.image_sha256));selectedCount.textContent=chosen.length+' references';board.innerHTML=chosen.map(x=>'<img src="'+esc(x.relative_image)+'" title="'+esc(x.filename)+'">').join('')}}document.querySelector('#clear').onclick=()=>{{selected.clear();save();render()}};document.querySelector('#export').onclick=()=>{{const chosen=items.filter(x=>selected.has(x.image_sha256));const blob=new Blob([JSON.stringify({{name:'ATLAS Curated Board',items:chosen}},null,2)],{{type:'application/json'}});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='atlas_curated_board.json';a.click();URL.revokeObjectURL(a.href)}};q.addEventListener('input',render);render();</script>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    print(f"Wrote {destination}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", type=Path, default=Path("output/atlas_discovery_index.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_CURATOR.html"))
    args = parser.parse_args()
    build(args.index, args.destination)


if __name__ == "__main__":
    main()
