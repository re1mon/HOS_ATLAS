from __future__ import annotations

import argparse
from pathlib import Path


def build(destination: Path) -> None:
    page = """<!doctype html><meta charset='utf-8'><title>ATLAS Big Medium Small Proposal</title>
<style>body{font:15px system-ui;margin:28px;background:#111;color:#eee;line-height:1.45}header,.panel{padding:20px;background:#20242a;border:1px solid #3b424d;margin-bottom:16px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}.card{background:#1b1e22;border:1px solid #343a43;padding:16px}.tag{display:inline-block;background:#303846;color:#cfe2ff;padding:5px 8px;margin:3px;border-radius:3px}.warn{color:#ffd27d}.good{color:#a7ffcc}</style>
<header><h1>HOS ATLAS — Big / Medium / Small Shape Proposal</h1><p>The public tag is only <strong>Shape hierarchy: Clear / Moderate / Unclear</strong>. The other measurements remain internal evidence and are not exposed as user-facing tags.</p></header>
<section class='panel'><h2>What ATLAS should measure</h2><div class='grid'><div class='card'><h2>1. Shape hierarchy</h2><p>Does the image clearly organize attention into a dominant large shape, supporting medium shapes, and accent small shapes?</p><span class='tag'>Clear</span><span class='tag'>Moderate</span><span class='tag'>Unclear</span></div><div class='card'><h2>2. Scale distribution</h2><p>Which scale group carries the visual weight?</p><span class='tag'>Balanced</span><span class='tag'>Big-dominant</span><span class='tag'>Medium-dominant</span><span class='tag'>Small-dominant</span><span class='tag'>Fragmented</span></div><div class='card'><h2>3. Shape coverage</h2><p>Estimate the screen-area share of large, medium, and small masses. These are approximate measurements, not universal rules.</p><span class='tag'>Large %</span><span class='tag'>Medium %</span><span class='tag'>Small %</span></div></div></section>
<section class='panel'><h2>Recommended ranking language</h2><p class='good'><strong>Strong hierarchy</strong> — clear dominant, supporting, and accent scale groups.</p><p><strong>Usable hierarchy</strong> — the scale relationship is readable but not strongly separated.</p><p class='warn'><strong>Weak hierarchy</strong> — shapes are too uniform, too fragmented, or lack a clear dominant relationship.</p><p>This is more useful than calling an image simply “good” or “poor,” because it explains what is happening compositionally.</p></section>
<section class='panel'><h2>How it should become automatic</h2><ol><li>The vision model proposes the shape groups and explains the visual hierarchy.</li><li>A measurable image pass estimates connected-mass area and saliency distribution.</li><li>ATLAS stores both the descriptive label and the approximate percentages.</li><li>Human calibration determines the boundaries for Strong, Usable, and Weak.</li></ol></section>
<section class='panel'><h2>Validation question</h2><p>Should this be the shape-analysis vocabulary: <strong>Shape hierarchy</strong>, <strong>Scale distribution</strong>, approximate <strong>Shape coverage</strong>, and calibrated <strong>Hierarchy quality</strong>?</p></section>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    print(f"Wrote {destination}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_SHAPE_HIERARCHY_PROPOSAL.html"))
    args = parser.parse_args()
    build(args.destination)


if __name__ == "__main__":
    main()
