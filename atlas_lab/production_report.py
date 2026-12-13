from __future__ import annotations

import argparse
import html
from pathlib import Path

from .database import AtlasDatabase


def build_report(database: Path, destination: Path) -> None:
    db = AtlasDatabase(database)
    rows = db.production_records()
    summary = db.summary()
    cards = []
    for row in rows:
        payload = row["payload_json"]
        status = html.escape(row["status"])
        source = html.escape(row["source_url"] or "No documented source attached")
        cards.append(
            f"<article><h2>{html.escape(row['filename'])}</h2>"
            f"<div class='status {status}'>{status.upper()}</div>"
            f"<p><b>Source:</b> {source}</p>"
            f"<details><summary>Stored production payload</summary><pre>{html.escape(payload)}</pre></details></article>"
        )
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Production Metadata Review</title>
    <style>body{{font:15px system-ui;margin:32px;background:#111;color:#eee}}header{{padding:20px;background:#20242a;border:1px solid #3b424d}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:16px;margin-top:20px}}article{{background:#1b1e22;padding:18px;border:1px solid #343a43}}h1{{margin-top:0}}h2{{font-size:17px;word-break:break-word}}.status{{display:inline-block;padding:4px 8px;border-radius:4px;font-size:12px;font-weight:700}}.unresolved{{background:#574318;color:#ffe8a3}}.verified{{background:#164f35;color:#b9ffd7}}.partial{{background:#4b2d62;color:#f0d7ff}}pre{{white-space:pre-wrap;max-height:300px;overflow:auto;color:#b7c8d9}}.stats{{display:flex;gap:24px;flex-wrap:wrap}}.stat b{{font-size:24px;display:block}}</style>
    <header><h1>HOS ATLAS — Phase 04 / ATLAS Cinema</h1><p>Production metadata intake and provenance review. Film-level information is never treated as shot-level information automatically.</p>
    <div class='stats'><div class='stat'><b>{summary['images']}</b>images</div><div class='stat'><b>{summary['production_records']}</b>records</div><div class='stat'><b>{summary['verified_production_records']}</b>verified</div></div></header>
    <main class='grid'>{''.join(cards)}</main>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    db.close()
    print(f"Wrote {destination}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_CINEMA_REVIEW.html"))
    args = parser.parse_args()
    build_report(args.database, args.destination)


if __name__ == "__main__":
    main()
