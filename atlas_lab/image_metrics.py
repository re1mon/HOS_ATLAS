from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp", ".ppm"}


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(chunk_size):
            digest.update(chunk)
    return digest.hexdigest()


def discover_images(folder: Path) -> list[Path]:
    return sorted(
        path for path in folder.rglob("*")
        if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS
    )


def measure_image(path: Path) -> dict[str, Any]:
    """Return measurable metadata. Pillow is intentionally optional."""
    result: dict[str, Any] = {
        "file_size_bytes": path.stat().st_size,
        "format": path.suffix.lower().lstrip("."),
    }
    try:
        from PIL import Image, ImageStat

        with Image.open(path) as image:
            result.update({
                "width": image.width,
                "height": image.height,
                "aspect_ratio": round(image.width / image.height, 5) if image.height else None,
                "mode": image.mode,
            })
            rgb = image.convert("RGB")
            stat = ImageStat.Stat(rgb)
            result["mean_rgb"] = [round(channel, 2) for channel in stat.mean]
            result["brightness_mean"] = round(sum(stat.mean) / 3.0, 2)
    except ImportError:
        result["measurement_warning"] = "Pillow is not available; only file metadata was measured."
    except Exception as exc:
        result["measurement_warning"] = f"Image measurement failed: {exc}"
    return result
