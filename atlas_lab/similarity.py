from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

from .discovery import build_index


def signature(path: Path) -> dict:
    from PIL import Image, ImageStat

    with Image.open(path) as image:
        rgb = image.convert("RGB")
        small = rgb.resize((8, 8))
        gray = small.convert("L")
        pixels = list(gray.getdata())
        average = sum(pixels) / len(pixels)
        ahash = "".join("1" if value >= average else "0" for value in pixels)
        stat = ImageStat.Stat(rgb)
        mean = [round(channel / 255.0, 4) for channel in stat.mean]
        aspect = round(image.width / image.height, 5) if image.height else 0.0
        return {"ahash": ahash, "mean_rgb": mean, "aspect_ratio": aspect}


def score(a: dict, b: dict) -> float:
    hash_similarity = sum(x == y for x, y in zip(a["signature"]["ahash"], b["signature"]["ahash"])) / 64.0
    color_similarity = 1.0 - sum(abs(x - y) for x, y in zip(a["signature"]["mean_rgb"], b["signature"]["mean_rgb"])) / 3.0
    aspect_similarity = max(0.0, 1.0 - abs(a["signature"]["aspect_ratio"] - b["signature"]["aspect_ratio"]) / 2.0)
    tag_a, tag_b = set(a["tags"]), set(b["tags"])
    tag_similarity = len(tag_a & tag_b) / max(1, len(tag_a | tag_b))
    return round(0.45 * hash_similarity + 0.25 * color_similarity + 0.10 * aspect_similarity + 0.20 * tag_similarity, 4)


def build_similarity(items: list[dict]) -> list[dict]:
    for item in items:
        item["signature"] = signature(Path(item["path"]))
    result = []
    for item in items:
        neighbors = sorted(
            ({"filename": other["filename"], "score": score(item, other)} for other in items if other is not item),
            key=lambda row: row["score"], reverse=True,
        )[:4]
        result.append({"filename": item["filename"], "relative_image": item["relative_image"], "tags": item["tags"], "neighbors": neighbors})
    return result


def write_report(data: list[dict], destination: Path) -> None:
    sections = []
    for row in data:
        neighbors = "".join(f"<figure><img src='../reference_images/{html.escape(n['filename'])}'><figcaption>{html.escape(n['filename'])}<br><b>{n['score']:.3f}</b></figcaption></figure>" for n in row["neighbors"])
        sections.append(f"<section><h2>{html.escape(row['filename'])}</h2><div class='row'><figure><img src='../reference_images/{html.escape(row['filename'])}'><figcaption>Query image</figcaption></figure>{neighbors}</div></section>")
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Visual Similarity</title><style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee}}section{{margin:24px 0;padding:16px;background:#1b1e22;border:1px solid #343a43}}.row{{display:flex;flex-wrap:wrap;gap:12px}}figure{{width:190px;margin:0}}img{{width:190px;height:120px;object-fit:cover;background:#090a0b}}figcaption{{font-size:12px;word-break:break-word;padding-top:5px}}h1{{border-bottom:1px solid #444;padding-bottom:15px}}small{{color:#a7b3c2}}</style><h1>HOS ATLAS — Visual Similarity Review</h1><p>Local perceptual similarity using image structure, average color, aspect ratio and validated tag overlap. Scores are relative recommendations, not semantic embeddings.</p>{''.join(sections)}"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_SIMILARITY_REVIEW.html"))
    parser.add_argument("--index", type=Path, default=Path("output/atlas_similarity_index.json"))
    args = parser.parse_args()
    data = build_similarity(build_index(args.database))
    args.index.parent.mkdir(parents=True, exist_ok=True)
    args.index.write_text(json.dumps({"engine": "perceptual-v1", "items": data}, indent=2), encoding="utf-8")
    write_report(data, args.destination)
    print(json.dumps({"items": len(data), "engine": "perceptual-v1", "destination": str(args.destination)}, indent=2))


if __name__ == "__main__":
    main()
