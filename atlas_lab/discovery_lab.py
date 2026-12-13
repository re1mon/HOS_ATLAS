from __future__ import annotations

import argparse
import html
import json
from pathlib import Path


def build(index_path: Path, similarity_path: Path, destination: Path) -> None:
    items = json.loads(index_path.read_text(encoding="utf-8"))["items"]
    similarity = {row["filename"]: row for row in json.loads(similarity_path.read_text(encoding="utf-8"))["items"]}
    for item in items:
        item["neighbors"] = similarity.get(item["filename"], {}).get("neighbors", [])
        item["relative_image"] = "../reference_images/" + item["filename"]
    tags = sorted({tag for item in items for tag in item.get("tag_keys", [])})
    labels = {"clear": "Shape hierarchy: Clear", "moderate": "Shape hierarchy: Moderate", "unclear": "Shape hierarchy: Unclear"}
    payload = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    tag_options = "".join(f"<option value='{html.escape(tag)}'>{html.escape(labels.get(tag, tag.replace(':', ': ').replace('-', ' ')))}</option>" for tag in tags)
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Discovery Lab</title>
    <style>body{{font:15px system-ui;margin:0;background:#101214;color:#eee}}header{{padding:22px 30px;background:#20242a;border-bottom:1px solid #3b424d;position:sticky;top:0;z-index:2}}h1{{margin:0 0 6px}}.controls{{display:flex;gap:10px;flex-wrap:wrap;margin-top:16px}}input,select{{padding:10px;background:#15171a;color:#fff;border:1px solid #58616d;font-size:14px}}input{{min-width:300px;flex:1}}main{{padding:24px 30px}}#count{{color:#a7b3c2}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}}article{{background:#1b1e22;border:1px solid #343a43;padding:12px;cursor:pointer}}article:hover{{border-color:#8fc7ff}}img{{width:100%;height:175px;object-fit:cover;background:#090a0b}}h2{{font-size:15px;word-break:break-word}}.tag{{display:inline-block;background:#303846;color:#cfe2ff;padding:3px 6px;margin:2px;border-radius:3px;font-size:12px}}.neighbors{{display:none;border-top:1px solid #343a43;margin-top:10px;padding-top:10px}}article.open .neighbors{{display:block}}.neighbor{{display:flex;gap:8px;margin:6px 0;align-items:center}}.neighbor img{{width:70px;height:46px}}.score{{color:#a7ffcc;font-weight:700}}</style>
    <header><h1>HOS ATLAS — Discovery Lab</h1><p>Search validated references, combine free-text terms with category-aware tags, then export the matching selection.</p><div class='controls'><input id='q' placeholder='Search: wide, low-key, painting, surreal'><select id='tag'><option value=''>All tags</option>{tag_options}</select><button id='export'>Export results</button></div><p id='count'></p></header><main><div id='grid' class='grid'></div></main>
    <script>const items={payload},labels={json.dumps(labels, ensure_ascii=False)};const q=document.querySelector('#q'),tag=document.querySelector('#tag'),grid=document.querySelector('#grid'),count=document.querySelector('#count'),exportButton=document.querySelector('#export');let currentRows=[];const knownTags=new Set(items.flatMap(x=>x.tags));const aliases={{'water color':'watercolor','oil painting':'oil-painting','film frame':'film-frame','concept art':'concept-art','digital painting':'digital-painting','3d render':'3d-render','low key':'low-key','high key':'high-key','medium key':'medium'}};function esc(s){{return String(s).replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]))}}function displayTag(t){{return labels[t]||t}}function matchesTerm(item,term){{if(knownTags.has(term))return item.tags.includes(term);return item.search_tokens.some(s=>s.includes(term))}}function render(){{let query=q.value.toLowerCase();Object.keys(aliases).forEach(alias=>{{query=query.replace(alias,aliases[alias])}});const terms=query.split(/\\s+/).filter(Boolean);const selected=tag.value;currentRows=items.filter(x=>(!selected||x.tag_keys.includes(selected))&&(!terms.length||terms.every(t=>matchesTerm(x,t))));count.textContent=currentRows.length+' of '+items.length+' references';grid.innerHTML=currentRows.map((x,i)=>'<article data-i="'+items.indexOf(x)+'"><img src="'+esc(x.relative_image)+'"><h2>'+esc(x.filename)+'</h2><div>'+x.tags.map(t=>'<span class="tag">'+esc(displayTag(t))+'</span>').join('')+'</div><div class="neighbors"><b>Visual neighbors</b>'+x.neighbors.map(n=>'<div class="neighbor"><img src="../reference_images/'+esc(n.filename)+'"><span>'+esc(n.filename)+'<br><span class="score">'+n.score.toFixed(3)+'</span></span></div>').join('')+'</div></article>').join('');document.querySelectorAll('article').forEach(a=>a.addEventListener('click',()=>a.classList.toggle('open')))}}q.addEventListener('input',render);tag.addEventListener('change',render);exportButton.onclick=()=>{{const blob=new Blob([JSON.stringify({{version:1,query:q.value,tag:tag.value,count:currentRows.length,items:currentRows}},null,2)],{{type:'application/json'}});const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='atlas_selection.json';a.click();URL.revokeObjectURL(a.href)}};render();</script>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    print(f"Wrote {destination}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", type=Path, default=Path("output/atlas_discovery_index.json"))
    parser.add_argument("--similarity", type=Path, default=Path("output/atlas_similarity_index.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_DISCOVERY_LAB.html"))
    args = parser.parse_args()
    build(args.index, args.similarity, args.destination)


if __name__ == "__main__":
    main()
