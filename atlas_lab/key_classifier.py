from __future__ import annotations

import argparse
import html
import json
import math
from pathlib import Path


def features(path: Path) -> list[float]:
    from PIL import Image

    with Image.open(path) as image:
        gray = image.convert("L").resize((64, 64))
        values = sorted(float(value) / 255.0 for value in gray.getdata())
    histogram = [0.0] * 8
    for value in values:
        histogram[min(7, int(value * 8))] += 1.0 / len(values)
    quantiles = [values[int((len(values) - 1) * fraction)] for fraction in (0.10, 0.25, 0.50, 0.75, 0.90)]
    mean = sum(values) / len(values)
    variance = sum((value - mean) ** 2 for value in values) / len(values)
    return histogram + quantiles + [mean, variance ** 0.5]


def distance(a: list[float], b: list[float], scales: list[float]) -> float:
    return math.sqrt(sum(((x - y) / scale) ** 2 for x, y, scale in zip(a, b, scales)))


def train(records: list[dict]) -> dict:
    anchors = []
    for record in records:
        path = Path(record.get("image_path", "")) if record.get("image_path") else Path("reference_images") / record["filename"]
        if not path.exists():
            continue
        anchors.append({"image_sha256": record["image_sha256"], "filename": record["filename"], "major": record["calibration"]["major"], "minor": record["calibration"]["minor"], "features": features(path)})
    if not anchors:
        raise ValueError("No calibration images are available")
    dimensions = len(anchors[0]["features"])
    scales = []
    for index in range(dimensions):
        values = [anchor["features"][index] for anchor in anchors]
        scales.append(max(0.001, max(values) - min(values)))
    return {"method": "calibrated-nearest-neighbor-v1", "feature_names": [f"hist_{i}" for i in range(8)] + ["p10", "p25", "p50", "p75", "p90", "mean", "std"], "scales": scales, "anchors": anchors}


def classify(model: dict, path: Path, excluded_sha: str | None = None) -> dict:
    vector = features(path)
    candidates = [anchor for anchor in model["anchors"] if anchor["image_sha256"] != excluded_sha]
    ranked = sorted((distance(vector, anchor["features"], model["scales"]), anchor) for anchor in candidates)
    nearest_distance, nearest = ranked[0]
    return {"major": nearest["major"], "minor": nearest["minor"], "confidence": round(1.0 / (1.0 + nearest_distance), 3), "distance": round(nearest_distance, 3), "nearest_reference": nearest["filename"]}


def build_report(calibration: Path, destination: Path, model_path: Path) -> None:
    records = json.loads(calibration.read_text(encoding="utf-8"))["records"]
    model = train(records)
    results = []
    correct_major = correct_minor = 0
    for record in records:
        prediction = classify(model, Path("reference_images") / record["filename"], record["image_sha256"])
        manual = record["calibration"]
        correct_major += prediction["major"] == manual["major"]
        correct_minor += prediction["minor"] == manual["minor"]
        results.append({"filename": record["filename"], "image": "../reference_images/" + record["filename"], "manual": manual, "prediction": prediction})
    model_path.parent.mkdir(parents=True, exist_ok=True)
    model_path.write_text(json.dumps(model, indent=2), encoding="utf-8")
    cards = "".join(f"<article><img src='{html.escape(row['image'])}'><h2>{html.escape(row['filename'])}</h2><p>Reference: {html.escape(row['manual']['major'])} overall key / {html.escape(row['manual']['minor'])} image contrast<br>Automatic leave-one-out: <b>{html.escape(row['prediction']['major'])}</b> overall key / <b>{html.escape(row['prediction']['minor'])}</b> image contrast<br>Confidence: {row['prediction']['confidence']}<br>Nearest reference: {html.escape(row['prediction']['nearest_reference'])}</p></article>" for row in results)
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Automatic Key Classifier</title><style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee}}header{{padding:20px;background:#20242a;border:1px solid #3b424d}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:16px;margin-top:20px}}article{{background:#1b1e22;border:1px solid #343a43;padding:12px}}img{{width:100%;height:180px;object-fit:cover}}h2{{font-size:15px;word-break:break-word}}.warn{{color:#ffd27d}}</style><header><h1>HOS ATLAS — Automatic Key Classifier</h1><p>Nearest-neighbor classifier trained from the approved calibration set using an 8-bin luminance histogram, percentile values, mean and spread.</p><p>Leave-one-out Overall key agreement: {correct_major}/{len(records)} · Image contrast agreement: {correct_minor}/{len(records)}</p><p class='warn'>This is an interpretable calibration baseline, not a claim that pixels can recover artistic intent perfectly.</p></header><main class='grid'>{cards}</main>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    print(json.dumps({"anchors": len(records), "major_leave_one_out": correct_major, "minor_leave_one_out": correct_minor, "report": str(destination)}, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--calibration", type=Path, default=Path("config/atlas_key_calibration.json"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_KEY_AUTO_REVIEW.html"))
    parser.add_argument("--model", type=Path, default=Path("config/atlas_key_classifier.json"))
    args = parser.parse_args()
    build_report(args.calibration, args.destination, args.model)


if __name__ == "__main__":
    main()
