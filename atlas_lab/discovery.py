from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path

from .database import AtlasDatabase


def _tokens(text: str) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9][a-z0-9-]+", text.lower()) if len(token) > 2}


def build_index(database: Path) -> list[dict]:
    db = AtlasDatabase(database)
    rows = [row for row in db.connection.execute("""SELECT i.*, a.result_json FROM images i
        LEFT JOIN analyses a ON a.image_sha256=i.image_sha256 AND a.status='completed' AND a.model='ollama:qwen2.5vl:3b' AND a.prompt_version='vision-lab-v6'
        ORDER BY i.filename""").fetchall() if Path(row["path"]).exists()]
    tag_rows = db.connection.execute("""SELECT a.image_sha256, t.category, t.term_id FROM tags t
        JOIN analyses a ON a.id=t.analysis_id WHERE a.status='completed' AND a.model='ollama:qwen2.5vl:3b' AND a.prompt_version='vision-lab-v6'""").fetchall()
    tags: dict[str, list[str]] = {}
    for row in tag_rows:
        tags.setdefault(row["image_sha256"], []).append(row["term_id"])
    items = []
    for row in rows:
        result = json.loads(row["result_json"]) if row["result_json"] else {}
        text = " ".join([row["filename"], " ".join(tags.get(row["image_sha256"], [])), json.dumps(result)])
        items.append({
            "image_sha256": row["image_sha256"], "filename": row["filename"],
            "path": row["path"], "relative_image": "../reference_images/" + row["filename"],
            "tags": sorted(set(tags.get(row["image_sha256"], []))),
            "tag_keys": sorted({f"{tag_row['category']}:{tag_row['term_id']}" for tag_row in tag_rows if tag_row["image_sha256"] == row["image_sha256"]}),
            "search_tokens": sorted(_tokens(text)),
            "width": row["width"], "height": row["height"], "format": row["format"],
        })
    db.close()
    return items


def write_report(items: list[dict], destination: Path, title: str) -> None:
    payload = json.dumps(items, ensure_ascii=False).replace("</", "<\\/")
    page = f"""<!doctype html><meta charset='utf-8'><title>{html.escape(title)}</title>
    <style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee}}header{{padding:20px;background:#20242a;border:1px solid #3b424d}}input{{width:min(720px,100%);padding:12px;background:#15171a;color:#fff;border:1px solid #58616d;font-size:16px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;margin-top:20px}}article{{background:#1b1e22;border:1px solid #343a43;padding:12px}}img{{width:100%;height:180px;object-fit:cover;background:#090a0b}}h2{{font-size:15px;word-break:break-word}}.tag{{display:inline-block;background:#303846;color:#cfe2ff;padding:3px 6px;margin:2px;border-radius:3px;font-size:12px}}#count{{color:#a7b3c2}}</style>
    <header><h1>{html.escape(title)}</h1><p>Local lexical discovery over ATLAS analyses and canonical tags. No external service or embedding model is required for this checkpoint.</p><input id='q' placeholder='Try: wide, low-key, desert, silhouette'><p id='count'></p></header><main id='grid' class='grid'></main>
    <script>const items={payload};const q=document.querySelector('#q'),grid=document.querySelector('#grid'),count=document.querySelector('#count');function render(){{const terms=q.value.toLowerCase().split(/\\s+/).filter(Boolean);const rows=items.map(x=>{{const hit=terms.filter(t=>x.search_tokens.some(s=>s.includes(t))).length;return {{x,hit}}}}).filter(x=>!terms.length||x.hit).sort((a,b)=>b.hit-a.hit||a.x.filename.localeCompare(b.x.filename));count.textContent=rows.length+' of '+items.length+' references';grid.innerHTML=rows.map(r=>'<article><img src="'+r.x.relative_image+'" alt=""><h2>'+r.x.filename+'</h2><div>'+r.x.tags.map(t=>'<span class="tag">'+t+'</span>').join('')+'</div><small>'+((r.x.width||'?')+' × '+(r.x.height||'?'))+'</small></article>').join('')}}q.addEventListener('input',render);render();</script>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--index", type=Path, default=Path("output/atlas_discovery_index.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_DISCOVERY_REVIEW.html"))
    args = parser.parse_args()
    items = build_index(args.database)
    args.index.parent.mkdir(parents=True, exist_ok=True)
    args.index.write_text(json.dumps({"engine": "lexical-v1", "items": items}, indent=2), encoding="utf-8")
    write_report(items, args.destination, "HOS ATLAS — Phase 06 / ATLAS Discovery")
    print(json.dumps({"items": len(items), "engine": "lexical-v1", "destination": str(args.destination)}, indent=2))


if __name__ == "__main__":
    main()
