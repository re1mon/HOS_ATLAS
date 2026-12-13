from __future__ import annotations

import argparse
import csv
from pathlib import Path


SCORE_FIELDS = [
    "overall_score_0_to_2", "subjects_score_0_to_2", "environment_score_0_to_2",
    "mood_score_0_to_2", "lighting_score_0_to_2", "shot_size_score_0_to_2",
    "camera_angle_score_0_to_2", "composition_score_0_to_2",
]


def summarize(source: Path, destination: Path) -> None:
    with source.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    lines = ["# ATLAS Human Evaluation Summary", "", f"Reviewed images: {len(rows)}", ""]
    scored = 0
    for field in SCORE_FIELDS:
        values = []
        for row in rows:
            try:
                values.append(float(row[field]))
            except (ValueError, KeyError):
                pass
        if values:
            scored += len(values)
            lines.append(f"- **{field}:** {sum(values) / len(values):.2f} average across {len(values)} scores")
        else:
            lines.append(f"- **{field}:** not scored")
    hallucinations = sum(1 for row in rows if row.get("hallucination_yes_no", "").strip().lower() == "yes")
    lines.extend(["", f"Hallucination flags: {hallucinations}", f"Individual scores recorded: {scored}"])
    if scored == 0:
        lines.extend(["", "No scores have been entered yet. Fill the evaluation template and rerun this command."])
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {destination}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize ATLAS human evaluation")
    parser.add_argument("--source", type=Path, default=Path("output/vision_lab/human_evaluation_template.csv"))
    parser.add_argument("--destination", type=Path, default=Path("output/vision_lab/HUMAN_EVALUATION_SUMMARY.md"))
    args = parser.parse_args()
    summarize(args.source, args.destination)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
