from __future__ import annotations

import argparse
import json
from pathlib import Path


TEMPLATE = """<!doctype html><meta charset='utf-8'><title>ATLAS Lighting Lab</title>
<style>body{font:15px system-ui;margin:0;background:#101214;color:#eee}header{padding:22px 30px;background:#20242a;border-bottom:1px solid #3b424d;position:sticky;top:0;z-index:2}h1{margin:0 0 6px}.controls{display:flex;gap:10px;flex-wrap:wrap;margin-top:16px}select,button{padding:10px;background:#15171a;color:#fff;border:1px solid #58616d;font-size:14px}main{padding:24px 30px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;margin-top:20px}article{background:#1b1e22;border:1px solid #343a43;padding:12px}img{width:100%;height:175px;object-fit:cover}.metric{margin:8px 0}.bar{height:9px;background:#30343a}.fill{height:9px;background:linear-gradient(90deg,#2c4b65,#f4c46b)}.face{color:#a7ffcc}.excluded{color:#ffb4a8}.note{color:#a7b3c2;font-size:13px}</style>
<header><h1>HOS ATLAS — Lighting Lab</h1><p>Face contrast ratio is the primary lighting metric: face light side compared with face shadow side. Labels use common production ratio language and are image-derived estimates, not light-meter readings.</p><div class='controls'><select id='sort'><option value='face_ratio'>Face contrast ratio</option><option value='brightness'>Brightness</option></select><button id='faces'>Show measured faces only</button><button id='all'>Show all</button></div><p id='count'></p></header><main><div id='grid' class='grid'></div></main>
<script>const items=__PAYLOAD__;const grid=document.querySelector('#grid'),count=document.querySelector('#count'),sort=document.querySelector('#sort');let facesOnly=false;function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c])}function value(x){const t=x.technical;return sort.value==='face_ratio'?(t.face_lighting.status==='measured'?t.face_lighting.ratio:-1):Number(t[sort.value]||0)}function render(){const rows=items.filter(x=>!facesOnly||x.technical.face_lighting.status==='measured').sort((a,b)=>value(b)-value(a));count.textContent=rows.length+' references';grid.innerHTML=rows.map(x=>{const t=x.technical,f=t.face_lighting,measured=f.status==='measured',face=measured?('Face contrast ratio: '+f.production_ratio+' estimated ('+f.stops+' stops; '+f.brighter_side+' brighter)'):('Face: '+f.status),ratio=measured?Math.min(100,Math.round(Number(f.ratio||0)/8*100)):0;return '<article><img src="../reference_images/'+esc(x.filename)+'"><h2>'+esc(x.filename)+'</h2><div class="metric">Face contrast ratio: <b>'+(measured?esc(f.production_ratio)+' estimated':'not measured')+'</b><div class="bar"><div class="fill" style="width:'+ratio+'%"></div></div></div><div class="metric">Brightness: <b>'+esc(t.brightness)+'</b></div><p class="'+(measured?'face':f.status==='excluded'?'excluded':'note')+'">'+esc(face)+'</p></article>'}).join('')}sort.addEventListener('change',render);document.querySelector('#faces').onclick=()=>{facesOnly=true;render()};document.querySelector('#all').onclick=()=>{facesOnly=false;render()};render();</script>"""


def build(index_path: Path, destination: Path) -> None:
    items = json.loads(index_path.read_text(encoding="utf-8"))["items"]
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(TEMPLATE.replace("__PAYLOAD__", json.dumps(items, ensure_ascii=False).replace("</", "<\\/")), encoding="utf-8")
    print(f"Wrote {destination}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", type=Path, default=Path("output/atlas_technical_index.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_LIGHTING_LAB.html"))
    args = parser.parse_args()
    build(args.index, args.destination)


if __name__ == "__main__":
    main()
