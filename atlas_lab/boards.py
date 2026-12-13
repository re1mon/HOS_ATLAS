from __future__ import annotations

import argparse
import html
import json
from collections import Counter
from pathlib import Path


def build_board(index_path: Path, destination: Path) -> None:
    items = json.loads(index_path.read_text(encoding="utf-8"))["items"]
    groups: dict[str, list[dict]] = {}
    for item in items:
        key = item["tags"][0] if item["tags"] else "unclassified"
        groups.setdefault(key, []).append(item)
    sections = []
    for key, group in sorted(groups.items()):
        cards = "".join(f"<figure><img src='../reference_images/{html.escape(x['filename'])}'><figcaption>{html.escape(x['filename'])}</figcaption></figure>" for x in group)
        sections.append(f"<section><h2>{html.escape(key)} <small>({len(group)})</small></h2><div class='row'>{cards}</div></section>")
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Boards</title><style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee}}section{{margin:25px 0}}h1{{border-bottom:1px solid #444;padding-bottom:15px}}.row{{display:flex;flex-wrap:wrap;gap:12px}}figure{{width:220px;margin:0;background:#1b1e22;padding:8px}}img{{width:220px;height:140px;object-fit:cover}}figcaption{{font-size:12px;word-break:break-word;padding-top:5px}}small{{color:#9aa8b8}}</style><h1>HOS ATLAS — Phase 09 / ATLAS Boards</h1><p>Deterministic moodboard grouping from the validated ATLAS vocabulary. No images were copied or modified.</p>{''.join(sections)}"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--index", type=Path, default=Path("output/atlas_discovery_index.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_BOARDS_REVIEW.html"))
    args = parser.parse_args()
    build_board(args.index, args.destination)
    print(f"Wrote {args.destination}")


if __name__ == "__main__":
    main()
