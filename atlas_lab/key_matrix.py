from __future__ import annotations

import argparse
import html
from pathlib import Path

from .database import AtlasDatabase


def build(database: Path, destination: Path) -> None:
    db = AtlasDatabase(database)
    rows = db.connection.execute("SELECT image_sha256, filename FROM images ORDER BY filename").fetchall()
    tag_rows = db.connection.execute("SELECT a.image_sha256, t.category, t.term_id FROM tags t JOIN analyses a ON a.id=t.analysis_id WHERE a.status='completed' AND t.category IN ('major_key','minor_key')").fetchall()
    keys: dict[str, dict[str, str]] = {}
    for row in tag_rows:
        keys.setdefault(row["image_sha256"], {})[row["category"]] = row["term_id"]
    cells = []
    for major in ("high", "medium", "low"):
        for minor in ("high", "medium", "low"):
            matches = [row for row in rows if keys.get(row["image_sha256"], {}).get("major_key") == major and keys.get(row["image_sha256"], {}).get("minor_key") == minor]
            cards = "".join(f"<figure><img src='../reference_images/{html.escape(row['filename'])}'><figcaption>{html.escape(row['filename'])}</figcaption></figure>" for row in matches)
            cells.append(f"<section><h2>Overall key: {major.title()}<br>Image contrast: {minor.title()}</h2><div class='cell'>{cards or '<p class=empty>No references</p>'}</div></section>")
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Key Contrast Matrix</title><style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee}}header{{padding:20px;background:#20242a;border:1px solid #3b424d;line-height:1.45}}.matrix{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:20px}}section{{background:#1b1e22;border:1px solid #343a43;padding:10px;min-height:180px}}h2{{font-size:14px;margin:2px 0 10px}}.cell{{display:flex;flex-wrap:wrap;gap:8px}}figure{{width:120px;margin:0}}img{{width:120px;height:76px;object-fit:cover}}figcaption{{font-size:11px;word-break:break-word;padding-top:3px}}.empty{{color:#a7b3c2}}</style><header><h1>HOS ATLAS — Overall Key / Image Contrast Matrix</h1><p><strong>Overall key</strong> asks whether most of the image is dark, middle, or light.</p><p><strong>Image contrast</strong> asks how far apart the dark and light values are.</p><p>These are independent tags, so one image can be low key with low, medium, or high contrast—and the same is true for medium and high key.</p><p>{len(rows)} references classified.</p></header><main class='matrix'>{''.join(cells)}</main>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    db.close()
    print(f"Wrote {destination}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_KEY_CONTRAST_MATRIX.html"))
    args = parser.parse_args()
    build(args.database, args.destination)


if __name__ == "__main__":
    main()
