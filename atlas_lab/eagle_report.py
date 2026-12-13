from __future__ import annotations

import argparse
import html
import json
from pathlib import Path


def build_report(plan_path: Path, destination: Path) -> None:
    data = json.loads(plan_path.read_text(encoding="utf-8"))
    api = data["api"]
    plan = data["plan"]
    available = "AVAILABLE" if api["available"] else "NOT RUNNING / NOT AVAILABLE"
    operations = "".join(
        f"<li>{html.escape(item['image_sha256'][:16])} — {html.escape(item['reason'])}</li>"
        for item in plan["operations"]
    ) or "<li>No Eagle writes proposed. No verified production records are currently available.</li>"
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Eagle Integration Review</title>
    <style>body{{font:15px system-ui;margin:32px;background:#111;color:#eee}}header,section{{background:#1b1e22;border:1px solid #343a43;padding:22px;margin-bottom:18px}}h1{{margin-top:0}}.pill{{display:inline-block;padding:6px 10px;border-radius:4px;background:#574318;color:#ffe8a3;font-weight:700}}.safe{{color:#b9ffd7}}code{{color:#b7c8d9}}</style>
    <header><h1>HOS ATLAS — Phase 05 / ATLAS Eagle</h1><p class='pill'>{available}</p><p>{html.escape(api['message'])}</p></header>
    <section><h2>Integration boundary</h2><p>Eagle is treated as an external library. This checkpoint only discovers the local API and creates a non-mutating write plan.</p><p class='safe'><b>Write enabled: {plan['write_enabled']}</b></p><p>Existing Eagle tags and annotations are not modified.</p></section>
    <section><h2>Proposed operations</h2><ul>{operations}</ul></section>
    <section><h2>Safety rules</h2><ul>{''.join(f'<li>{html.escape(rule)}</li>' for rule in plan['safety'])}</ul></section>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    print(f"Wrote {destination}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", type=Path, default=Path("output/atlas_eagle_plan.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_EAGLE_REVIEW.html"))
    args = parser.parse_args()
    build_report(args.plan, args.destination)


if __name__ == "__main__":
    main()
