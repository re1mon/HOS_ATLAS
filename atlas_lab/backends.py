from __future__ import annotations

import base64
import json
import io
import time
from pathlib import Path
from urllib import request
from urllib.error import URLError
from typing import Protocol

try:
    from PIL import Image
except ImportError:  # pragma: no cover - optional runtime acceleration
    Image = None


class VisionBackend(Protocol):
    name: str

    def analyze(self, image_path: Path, prompt: str) -> dict:
        ...


class MockBackend:
    """Safe validation backend; it never pretends to be AI inference."""

    name = "mock-validation-backend"

    def analyze(self, image_path: Path, prompt: str) -> dict:
        return {
            "backend_note": "Mock output only. No vision model was used.",
            "description": "",
            "subjects": [],
            "environment": "",
            "mood": "",
            "shot_size": "",
            "camera_angle": "",
            "composition": [],
            "lighting": "",
            "optical_effects": [],
            "media_type": "",
            "art_medium": "",
            "art_style": [],
        }


class OllamaBackend:
    """Small standard-library adapter for a local Ollama vision endpoint."""

    def __init__(self, model: str, url: str = "http://127.0.0.1:11434/api/generate", max_image_dimension: int | None = None):
        self.model = model
        self.url = url
        self.max_image_dimension = max_image_dimension
        suffix = f"@{max_image_dimension}px" if max_image_dimension else ""
        self.name = f"ollama:{model}{suffix}"

    def _image_bytes(self, image_path: Path) -> bytes:
        original = image_path.read_bytes()
        if not self.max_image_dimension or Image is None:
            return original
        with Image.open(io.BytesIO(original)) as image:
            if max(image.size) <= self.max_image_dimension:
                return original
            image = image.convert("RGB")
            image.thumbnail((self.max_image_dimension, self.max_image_dimension), Image.Resampling.LANCZOS)
            output = io.BytesIO()
            image.save(output, format="JPEG", quality=92, optimize=True)
            return output.getvalue()

    def analyze(self, image_path: Path, prompt: str) -> dict:
        encoded = base64.b64encode(self._image_bytes(image_path)).decode("ascii")
        payload = {
            "model": self.model,
            "prompt": prompt,
            "images": [encoded],
            "stream": False,
            "format": "json",
            "options": {"temperature": 0},
        }
        body = json.dumps(payload).encode("utf-8")
        request_obj = request.Request(self.url, data=body, headers={"Content-Type": "application/json"})
        for attempt in range(2):
            try:
                with request.urlopen(request_obj, timeout=300) as response:
                    response_data = json.loads(response.read().decode("utf-8"))
                break
            except (ConnectionAbortedError, ConnectionResetError, TimeoutError, URLError):
                if attempt == 1:
                    raise
                time.sleep(1.0)
        raw = response_data.get("response", "")
        if isinstance(raw, dict):
            result = raw
        else:
            try:
                result = json.loads(raw)
            except json.JSONDecodeError as exc:
                cleaned = raw.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("\n", 1)[1] if "\n" in cleaned else cleaned
                    cleaned = cleaned.rsplit("```", 1)[0].strip()
                try:
                    result, _ = json.JSONDecoder().raw_decode(cleaned)
                except json.JSONDecodeError:
                    preview = raw[:400].replace("\n", " ")
                    raise ValueError(f"Model returned malformed JSON: {exc}; response preview: {preview}") from exc
        normalized = []
        for key, field in result.items():
            if not isinstance(field, dict) or field.get("provenance") != "unknown":
                continue
            value = field.get("value")
            if value not in (None, "", [], {}):
                field["value"] = [] if isinstance(value, list) else ""
                normalized.append(key)
        if normalized:
            result["_normalization_note"] = (
                "Cleared non-empty values returned with unknown provenance: "
                + ", ".join(sorted(normalized))
            )
        return result
