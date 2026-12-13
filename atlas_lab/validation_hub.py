from __future__ import annotations

from pathlib import Path


def main() -> None:
    destination = Path("output/ATLAS_ALL_PHASES_REVIEW.html")
    links = [
        ("Phase 05 — Eagle", "ATLAS_EAGLE_REVIEW.html", "Live API detected; read-only plan with zero writes."),
        ("Phase 06 — Discovery", "ATLAS_DISCOVERY_REVIEW.html", "Search the 12-image index using tags and analysis text."),
        ("Phase 06 — Visual Similarity", "ATLAS_SIMILARITY_REVIEW.html", "Inspect four ranked visual neighbors for every reference."),
        ("Phase 06 — Discovery Lab", "ATLAS_DISCOVERY_LAB.html", "Combine text search, tag filtering and visual neighbors."),
        ("Curator — Board Builder", "ATLAS_CURATOR.html", "Select references and assemble a local creative board."),
        ("Technical Analysis", "ATLAS_TECHNICAL_REVIEW.html", "Inspect measurable image properties and near-duplicate candidates."),
        ("Reference Inspector", "ATLAS_INSPECTOR.html", "Review one reference across tags, metrics, neighbors and provenance."),
        ("Automatic Review Queue", "ATLAS_AUTOMATIC_REVIEW_QUEUE.html", "Review only uncertain or conflicting automatic tag decisions."),
        ("Face Lighting Validation", "ATLAS_FACE_LIGHTING_REVIEW.html", "Visually verify face boxes and bright/dark split lines."),
        ("Lighting Lab", "ATLAS_LIGHTING_LAB.html", "Sort and compare global and face-side lighting measurements."),
        ("Face Ratio Review", "ATLAS_FACE_RATIO_REVIEW.html", "Approve or correct production-style face light labels."),
        ("Automatic Tagger Review", "ATLAS_TAGGER_REVIEW.html", "Validate the core AI-generated canonical tags."),
        ("Vision Lab Summary", "ATLAS_VISION_LAB_SUMMARY.html", "Review aggregate tag coverage and current automatic-pipeline state."),
        ("Tag Validation", "ATLAS_TAG_VALIDATION.html", "Approve, reject or correct individual automatic tags."),
        ("Tag Review Apply Tool", "ATLAS_TAG_VALIDATION.html", "Export reviewed corrections, preview with scripts/apply_tag_review.ps1, then apply deliberately."),
        ("Key / Contrast Matrix", "ATLAS_KEY_CONTRAST_MATRIX.html", "Understand the independent Overall key and Image contrast tags."),
        ("Key Calibration", "ATLAS_KEY_CALIBRATION.html", "Correct Overall key and Image contrast labels to refine the classifier."),
        ("Automatic Key Classifier", "ATLAS_KEY_AUTO_REVIEW.html", "Compare automatic key predictions against your calibration."),
        ("Key Method Comparison", "ATLAS_KEY_METHOD_COMPARISON.html", "Compare three methods measuring the same Overall key and Image contrast tags."),
        ("Key Tagging Decision", "ATLAS_KEY_TAGGING_DECISION.html", "Validate the proposed division of responsibility between vision, pixel, and face analysis."),
        ("Hybrid Tagging Review", "ATLAS_HYBRID_TAGGING_REVIEW.html", "Inspect tag-source provenance and disagreement status for every reference."),
        ("Big / Medium / Small Proposal", "ATLAS_SHAPE_HIERARCHY_PROPOSAL.html", "Validate the proposed shape hierarchy and scale-distribution vocabulary."),
        ("Phase 07 — Interface", "ATLAS_INTERFACE_REVIEW.html", "Standalone local browser interface prototype."),
        ("Phase 08 — HARVEST", "atlas_harvest_manifest.json", "Read-only folder handoff manifest; no files copied or moved."),
        ("Phase 09 — Boards", "ATLAS_BOARDS_REVIEW.html", "Deterministic vocabulary-based moodboard grouping."),
    ]
    rows = "".join(f"<article><h2>{title}</h2><p>{description}</p><a href='{href}'>Open review</a></article>" for title, href, description in links)
    page = f"""<!doctype html><meta charset='utf-8'><title>HOS ATLAS — All Phases Review</title><style>body{{font:16px system-ui;margin:40px;background:#111;color:#eee}}header{{padding:24px;background:#20242a;border:1px solid #3b424d}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;margin-top:22px}}article{{background:#1b1e22;border:1px solid #343a43;padding:20px}}a{{color:#8fc7ff;font-weight:700}}</style><header><h1>HOS ATLAS — Full Roadmap Prototype Review</h1><p>Phases 01–09 are represented in the local project workspace. This hub is the visual checkpoint for the remaining roadmap slices.</p></header><main class='grid'>{rows}</main>"""
    destination.write_text(page, encoding="utf-8")
    print(f"Wrote {destination}")


if __name__ == "__main__":
    main()
