from __future__ import annotations

import json
from dataclasses import dataclass
from urllib.error import URLError, HTTPError
from urllib.request import Request, urlopen
from typing import Any


@dataclass
class EagleStatus:
    available: bool
    base_url: str
    message: str
    app: dict[str, Any] | None = None
    library: dict[str, Any] | None = None


class EagleClient:
    def __init__(self, base_url: str = "http://localhost:41595"):
        self.base_url = base_url.rstrip("/")

    def _request(self, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        data = None if payload is None else json.dumps(payload).encode("utf-8")
        request = Request(self.base_url + path, data=data, headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=2.0) as response:
            return json.loads(response.read().decode("utf-8"))

    def probe(self) -> EagleStatus:
        try:
            app = self._request("/api/v2/app/info")
            library = self._request("/api/v2/library/info")
            return EagleStatus(True, self.base_url, "Eagle API responded", app, library)
        except (URLError, HTTPError, TimeoutError, ValueError, OSError) as exc:
            return EagleStatus(False, self.base_url, f"Eagle API unavailable: {exc}")


def build_write_plan(production_records: list[dict[str, Any]]) -> dict[str, Any]:
    """Build a non-mutating plan. Only verified records can propose Eagle writes."""
    operations = []
    for record in production_records:
        if record.get("status") != "verified":
            continue
        operations.append({
            "image_sha256": record["image_sha256"],
            "operation": "review-before-update",
            "reason": "Verified source record is available; preserve existing Eagle tags and annotation.",
        })
    return {
        "write_enabled": False,
        "operations": operations,
        "safety": [
            "No Eagle item is modified while generating this plan.",
            "Existing Eagle tags must be preserved when a write is later approved.",
            "A user-approved write step is required for every future batch.",
        ],
    }
