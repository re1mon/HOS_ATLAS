from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from .vocabulary import validate_vocabulary


def generate(source: Path, destination: Path) -> None:
    data = json.loads(source.read_text(encoding="utf-8"))
    errors = validate_vocabulary(data)
    sections = []
    for category, spec in data["categories"].items():
        terms = []
        for term in spec["terms"]:
            aliases = ", ".join(term.get("aliases", [])) or "—"
            terms.append(
                f"<tr><td><code>{html.escape(term['id'])}</code></td>"
                f"<td>{html.escape(term['label'])}</td><td>{html.escape(aliases)}</td>"
                f"<td>{html.escape(term['definition'])}</td></tr>"
            )
        sections.append(
            f"<section><h2>{html.escape(category)} <small>{html.escape(spec['cardinality'])}</small></h2>"
            f"<table><thead><tr><th>ID</th><th>Label</th><th>Aliases</th><th>Definition</th></tr></thead>"
            f"<tbody>{''.join(terms)}</tbody></table></section>"
        )
    validation = "VALID — no schema errors" if not errors else "INVALID — " + "; ".join(errors)
    document = (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        "<title>HOS ATLAS Vocabulary Review</title><style>"
        "body{font-family:Segoe UI,Arial,sans-serif;background:#151719;color:#e8e8e8;margin:0;padding:24px}"
        "h1{margin:0 0 6px}.intro{color:#aeb4b8}.status{padding:10px 14px;background:#1f4937;border-radius:6px;margin:18px 0}"
        "section{background:#222629;border:1px solid #3a4145;border-radius:8px;margin:18px 0;overflow:hidden}"
        "h2{font-size:19px;padding:14px 16px;margin:0;background:#293238}small{font-size:12px;color:#aeb4b8;text-transform:uppercase}"
        "table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:9px 12px;border-top:1px solid #3a4145;text-align:left;vertical-align:top}th{color:#9fc4d2}code{color:#c4e7f2}"
        "</style></head><body>"
        f"<h1>{html.escape(data['name'])}</h1>"
        f"<p class='intro'>Version {html.escape(data['version'])} · Phase 02 review vocabulary · independent ATLAS terminology</p>"
        f"<div class='status'>{html.escape(validation)}</div>{''.join(sections)}</body></html>"
    )
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(document, encoding="utf-8")
    print(f"Wrote {destination}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a visual vocabulary review board")
    parser.add_argument("--source", type=Path, default=Path("vocabulary/atlas_cinematic_v2.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_VOCABULARY_REVIEW.html"))
    args = parser.parse_args()
    generate(args.source, args.destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
