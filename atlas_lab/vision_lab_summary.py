from __future__ import annotations

import argparse
import html
import json
from collections import Counter
from pathlib import Path

from .database import AtlasDatabase


def build(database: Path, destination: Path) -> None:
    db = AtlasDatabase(database)
    rows = db.connection.execute("SELECT a.model, a.prompt_version, a.result_json, i.filename FROM analyses a JOIN images i ON i.image_sha256=a.image_sha256 WHERE a.status='completed' ORDER BY i.filename").fetchall()
    category_counts: Counter[str] = Counter()
    term_counts: Counter[str] = Counter()
    for row in db.connection.execute("SELECT t.category, t.term_id FROM tags t JOIN analyses a ON a.id=t.analysis_id WHERE a.status='completed'"):
        category_counts[row["category"]] += 1
        term_counts[f"{row['category']}:{row['term_id']}"] += 1
    shape_counts = Counter()
    missing_shape = []
    for row in rows:
        result = json.loads(row["result_json"])
        field = result.get("visual", {}).get("shape_hierarchy", {})
        value = field.get("value") if isinstance(field, dict) else ""
        if value:
            shape_counts[str(value).lower()] += 1
        else:
            missing_shape.append(row["filename"])
    model = rows[0]["model"] if rows else "unknown"
    prompt = rows[0]["prompt_version"] if rows else "unknown"
    category_rows = "".join(f"<tr><td>{html.escape(category.replace('_', ' ').title())}</td><td>{count}</td></tr>" for category, count in sorted(category_counts.items()))
    shape_rows = "".join(f"<div class='stat'><strong>{count}</strong><span>{html.escape(label.title())}</span></div>" for label, count in (("clear", shape_counts["clear"]), ("moderate", shape_counts["moderate"]), ("unclear", shape_counts["unclear"])))
    missing = ", ".join(html.escape(name) for name in missing_shape) or "None"
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Vision Lab Summary</title>
<style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee;line-height:1.45}}header,.panel{{padding:20px;background:#20242a;border:1px solid #3b424d;margin-bottom:16px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px}}.card{{background:#1b1e22;border:1px solid #343a43;padding:16px}}.stat{{display:inline-flex;flex-direction:column;min-width:100px;margin:6px;padding:12px;background:#292f37;text-align:center}}.stat strong{{font-size:26px;color:#a7ffcc}}table{{width:100%;border-collapse:collapse}}td,th{{border-bottom:1px solid #424852;padding:7px;text-align:left}}a{{color:#8fc7ff;font-weight:700;margin-right:18px}}.muted{{color:#a7b3c2}}.warn{{color:#ffd27d}}</style>
<header><h1>HOS ATLAS — Vision Lab Summary</h1><p>Aggregate checkpoint for the automatic tagging system. This report does not replace image-level review.</p><p class='muted'>Model: {html.escape(model)} · Prompt: {html.escape(prompt)} · References: {len(rows)}</p><p><a href='ATLAS_TAGGER_REVIEW.html'>Tagger review</a><a href='ATLAS_DISCOVERY_LAB.html'>Discovery lab</a><a href='ATLAS_AUTOMATIC_REVIEW_QUEUE.html'>Review queue</a></p></header>
<section class='panel'><h2>Shape hierarchy coverage</h2><div class='grid'>{shape_rows}</div><p class='muted'>Public tag shown to users: Clear / Moderate / Unclear.</p><p class='warn'>No claim: {missing}</p></section>
<section class='panel'><h2>Canonical tag coverage</h2><table><tr><th>Category</th><th>Tag rows</th></tr>{category_rows}</table></section>
<section class='panel'><h2>Current pipeline state</h2><div class='grid'><div class='card'><strong>Vision model</strong><br>Semantic cinematic interpretation</div><div class='card'><strong>Pixel analysis</strong><br>Overall key and Image contrast</div><div class='card'><strong>Face measurement</strong><br>Production-style face Contrast ratio</div><div class='card'><strong>Review feedback</strong><br>Saved separately until explicitly applied</div></div></section>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    db.close()
    print(f"Wrote {destination}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_VISION_LAB_SUMMARY.html"))
    args = parser.parse_args()
    build(args.database, args.destination)


if __name__ == "__main__":
    main()
