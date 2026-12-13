from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from .backends import OllamaBackend
from .image_metrics import discover_images
from .prompt import BALANCED_PROMPT, BALANCED_PROMPT_VERSION


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark the balanced ATLAS tagging prompt")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--model", default="qwen2.5vl:3b")
    args = parser.parse_args()
    images = discover_images(args.folder)[:args.limit]
    backend = OllamaBackend(args.model)
    results = []
    started = time.perf_counter()
    for image in images:
        image_started = time.perf_counter()
        try:
            value = backend.analyze(image, BALANCED_PROMPT)
            results.append({"filename": image.name, "seconds": round(time.perf_counter() - image_started, 3), "fields": len(value), "error": ""})
        except Exception as exc:
            results.append({"filename": image.name, "seconds": round(time.perf_counter() - image_started, 3), "fields": 0, "error": f"{type(exc).__name__}: {exc}"})
    payload = {"prompt_version": BALANCED_PROMPT_VERSION, "model": backend.name, "images": len(images), "elapsed_seconds": round(time.perf_counter() - started, 3), "results": results}
    Path("output").mkdir(exist_ok=True)
    Path("output/balanced_tag_benchmark.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))


if __name__ == "__main__":
    main()
