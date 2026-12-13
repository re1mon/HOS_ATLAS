from __future__ import annotations

import argparse
import html
import json
import math
from pathlib import Path

from .discovery import build_index


def detect_contact_sheet(path: Path) -> bool:
    """Detect regular thumbnail/frame grids without invoking the vision model."""
    from PIL import Image

    if "contact sheet" in path.name.lower() or "contact_sheet" in path.name.lower():
        return True
    try:
        with Image.open(path) as image:
            gray = image.convert("L")
            gray.thumbnail((256, 256))
            width, height = gray.size
            if width < 96 or height < 96:
                return False
            pixels = list(gray.getdata())
            vertical = []
            horizontal = []
            for x in range(width):
                column = pixels[x::width]
                vertical.append(sum(value <= 12 or value >= 243 for value in column) / height > 0.82)
            for y in range(height):
                row = pixels[y * width:(y + 1) * width]
                horizontal.append(sum(value <= 12 or value >= 243 for value in row) / width > 0.82)

            def groups(values: list[bool]) -> list[int]:
                centers = []
                start = None
                for index, value in enumerate(values):
                    if value and start is None:
                        start = index
                    if start is not None and (not value or index == len(values) - 1):
                        end = index if value else index - 1
                        center = (start + end) // 2
                        if 5 < center < len(values) - 6:
                            centers.append(center)
                        start = None
                return centers

            return len(groups(vertical)) >= 2 and len(groups(horizontal)) >= 2
    except (OSError, ValueError):
        return False


def measure(path: Path, face_overrides: dict[str, str] | None = None) -> dict:
    from PIL import Image, ImageFilter, ImageStat

    with Image.open(path) as image:
        rgb = image.convert("RGB")
        small = rgb.resize((64, 64))
        stat = ImageStat.Stat(rgb)
        mean = [round(channel, 2) for channel in stat.mean]
        gray = small.convert("L")
        pixels = list(gray.getdata())
        brightness = round(sum(pixels) / len(pixels), 2)
        contrast = round((sum((value - brightness) ** 2 for value in pixels) / len(pixels)) ** 0.5, 2)
        luminance = sorted(0.2126 * (r / 255.0) + 0.7152 * (g / 255.0) + 0.0722 * (b / 255.0) for r, g, b in small.getdata())
        low = luminance[max(0, int(len(luminance) * 0.05))]
        high = luminance[min(len(luminance) - 1, int(len(luminance) * 0.95))]
        contrast_ratio = round((high + 0.05) / (low + 0.05), 2)
        edges = gray.filter(ImageFilter.FIND_EDGES)
        sharpness = round(ImageStat.Stat(edges).mean[0], 2)
        bins = [0] * 8
        for r, g, b in small.getdata():
            bins[(max(r, g, b) // 32) % 8] += 1
        dominant_bin = max(range(8), key=bins.__getitem__)
        dominant_value = min(255, dominant_bin * 32 + 16)
        palette = [f"#{int(channel):02x}{int(channel):02x}{int(channel):02x}" for channel in (dominant_value,)]
        excluded = (face_overrides or {}).get(path.name)
        face_result = {"status": "excluded", "reason": excluded} if excluded else face_lighting(path)
        return {"width": image.width, "height": image.height, "brightness": brightness, "contrast": contrast, "contrast_ratio": contrast_ratio, "contrast_ratio_method": "95th/5th percentile relative luminance", "face_lighting": face_result, "sharpness": sharpness, "mean_rgb": mean, "dominant_palette": palette}


def face_lighting(path: Path) -> dict:
    """Estimate left/right face illumination when the optional local detector finds a face."""
    try:
        import cv2
    except ImportError:
        return {"status": "unavailable", "reason": "opencv-python-headless is not on the active Python path"}
    # Some bundled/minimal OpenCV builds can decode images but omit the
    # objdetect module. Face contrast is optional; it must never prevent the
    # rest of the AI tags from being returned.
    if not hasattr(cv2, "CascadeClassifier") or not hasattr(cv2, "data"):
        return {"status": "unavailable", "reason": "the bundled OpenCV build has no face detector"}
    image = cv2.imread(str(path))
    if image is None:
        return {"status": "unavailable", "reason": "image could not be decoded by OpenCV"}
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    detector = cv2.CascadeClassifier(str(Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"))
    # Dark cinematic frames and eyeglasses often produce a weaker Haar
    # response. Three agreeing detections is the useful threshold here; the
    # largest detected face is still selected below.
    faces = detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=3, minSize=(40, 40))
    if len(faces) == 0:
        return {"status": "not-detected", "reason": "no face detected"}
    x, y, width, height = max(faces, key=lambda face: face[2] * face[3])
    crop = gray[y:y + height, x:x + width]
    midpoint = max(1, width // 2)
    left = float(crop[:, :midpoint].mean())
    right = float(crop[:, midpoint:].mean())
    bright, dark = max(left, right), min(left, right)
    ratio = round((bright + 5.0) / (dark + 5.0), 2)
    production_ratios = [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 8.0, 16.0]
    nearest = min(production_ratios, key=lambda candidate: abs(math.log2(max(ratio, 1.0)) - math.log2(candidate)))
    return {"status": "measured", "ratio": ratio, "contrast_ratio": ratio, "production_ratio": f"{nearest:g}:1", "stops": round(math.log2(max(ratio, 1.0)), 2), "brighter_side": "left" if left >= right else "right", "left_mean_luminance": round(left, 2), "right_mean_luminance": round(right, 2), "face_bbox": [int(x), int(y), int(width), int(height)], "measurement": "face light side compared with face shadow side", "method": "Haar face detection plus left/right mean grayscale luminance; nearest production ratio label"}


def average_hash(path: Path) -> str:
    from PIL import Image

    with Image.open(path) as image:
        gray = image.convert("L").resize((8, 8))
        values = list(gray.getdata())
        average = sum(values) / len(values)
        return "".join("1" if value >= average else "0" for value in values)


def hamming(a: str, b: str) -> int:
    return sum(x != y for x, y in zip(a, b))


def build_report(database: Path, destination: Path, index_path: Path) -> dict:
    overrides_path = Path("config/face_lighting_overrides.json")
    overrides = json.loads(overrides_path.read_text(encoding="utf-8")).get("exclude_filenames", {}) if overrides_path.exists() else {}
    items = build_index(database)
    for item in items:
        item["technical"] = measure(Path(item["path"]), overrides)
        item["ahash"] = average_hash(Path(item["path"]))
    near_duplicates = []
    for i, current in enumerate(items):
        for other in items[i + 1:]:
            distance = hamming(current["ahash"], other["ahash"])
            if distance <= 8:
                near_duplicates.append({"a": current["filename"], "b": other["filename"], "distance": distance})
    cards = []
    for item in items:
        metrics = item["technical"]
        face = metrics['face_lighting']
        face_line = f"Face contrast ratio: {face.get('production_ratio')} estimated ({face.get('stops')} stops; {face.get('brighter_side')} side brighter)" if face.get('status') == 'measured' else f"Face contrast ratio: {face.get('status')}"
        cards.append(f"<article><img src='../reference_images/{html.escape(item['filename'])}'><h2>{html.escape(item['filename'])}</h2><p>Resolution: {metrics['width']} × {metrics['height']}<br>Brightness: {metrics['brightness']}<br>Contrast spread: {metrics['contrast']}<br>{html.escape(face_line)}<br>Mean RGB: {metrics['mean_rgb']}</p><span class='swatch' style='background:{metrics['dominant_palette'][0]}'></span> dominant tone</article>")
    pairs = "".join(f"<li>{html.escape(pair['a'])} ↔ {html.escape(pair['b'])} — hash distance {pair['distance']}</li>" for pair in near_duplicates) or "<li>No near-duplicate pairs below the threshold of 8 bits.</li>"
    page = f"""<!doctype html><meta charset='utf-8'><title>ATLAS Technical Analysis</title><style>body{{font:15px system-ui;margin:28px;background:#111;color:#eee}}header{{padding:20px;background:#20242a;border:1px solid #3b424d}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px;margin-top:20px}}article{{background:#1b1e22;border:1px solid #343a43;padding:12px}}img{{width:100%;height:160px;object-fit:cover}}h2{{font-size:15px;word-break:break-word}}.swatch{{display:inline-block;width:18px;height:18px;vertical-align:middle;border:1px solid #fff}}section{{margin-top:24px;padding:18px;background:#1b1e22;border:1px solid #343a43}}</style><header><h1>HOS ATLAS — Technical Analysis</h1><p>Pixel-derived measurements only. Contrast ratio uses 95th/5th percentile relative luminance; it is not a camera or lens measurement. Sharpness is an edge-energy proxy; dominant tone is a coarse 8-bin estimate.</p><p>{len(items)} images inspected · {len(near_duplicates)} near-duplicate pairs</p></header><section><h2>Near-duplicate candidates</h2><ul>{pairs}</ul></section><main class='grid'>{''.join(cards)}</main>"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page, encoding="utf-8")
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(json.dumps({"method": "pixel-metrics-v1", "near_duplicate_hamming_threshold": 8, "items": items, "near_duplicates": near_duplicates}, indent=2), encoding="utf-8")
    return {"images": len(items), "near_duplicates": len(near_duplicates)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=Path("database/atlas_phase03.sqlite"))
    parser.add_argument("--destination", type=Path, default=Path("output/ATLAS_TECHNICAL_REVIEW.html"))
    parser.add_argument("--index", type=Path, default=Path("output/atlas_technical_index.json"))
    args = parser.parse_args()
    print(json.dumps(build_report(args.database, args.destination, args.index), indent=2))


if __name__ == "__main__":
    main()
