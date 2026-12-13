from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from atlas_lab.backends import OllamaBackend
from atlas_lab.run_lab import build_record


def main() -> int:
    if len(sys.argv) < 2:
        raise SystemExit("usage: python scripts/benchmark_image_preprocessing.py IMAGE [IMAGE ...]")
    images = [Path(value) for value in sys.argv[1:]]
    results = []
    for image in images:
        row = {"image": str(image), "original_seconds": None, "bounded_seconds": None, "original_tags": {}, "bounded_tags": {}, "error": ""}
        try:
            for label, backend in (("bounded", OllamaBackend("qwen2.5vl:3b", max_image_dimension=1600)), ("original", OllamaBackend("qwen2.5vl:3b"))):
                started = time.perf_counter()
                record = build_record(image, Path("output") / "preprocess_benchmark" / label, backend, use_cache=False)
                row[f"{label}_seconds"] = round(time.perf_counter() - started, 3)
                row[f"{label}_tags"] = record.tags
        except Exception as exc:
            row["error"] = f"{type(exc).__name__}: {exc}"
        results.append(row)
    output = Path("output/image_preprocessing_benchmark.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"model": "qwen2.5vl:3b", "max_image_dimension": 1600, "results": results}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))
    return 0 if all(not row["error"] for row in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
