from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def gpu_snapshot() -> dict[str, Any]:
    query = "name,memory.total,memory.used,utilization.gpu,driver_version"
    try:
        result = subprocess.run(
            ["nvidia-smi", f"--query-gpu={query}", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10, check=True,
        )
        values = [part.strip() for part in result.stdout.strip().split(",")]
        return dict(zip(("name", "memory_total_mb", "memory_used_mb", "gpu_utilization_percent", "driver_version"), values))
    except (OSError, subprocess.SubprocessError) as exc:
        return {"available": False, "error": str(exc)}


def write_run_metadata(destination: Path, *, started: float, finished: float, image_count: int, cache_hits: int, model: str, prompt_version: str, output_root: Path) -> None:
    data = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "image_count": image_count,
        "cache_hits": cache_hits,
        "inference_required": max(image_count - cache_hits, 0),
        "total_processing_seconds": round(finished - started, 4),
        "average_processing_seconds": round((finished - started) / image_count, 4) if image_count else 0,
        "model": model,
        "prompt_version": prompt_version,
        "output_root": str(output_root.resolve()),
        "gpu_snapshot_after_run": gpu_snapshot(),
    }
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
