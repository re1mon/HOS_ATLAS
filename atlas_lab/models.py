from __future__ import annotations

from dataclasses import dataclass, asdict, field
from typing import Any
import json


VALID_PROVENANCE = {"verified", "measured", "inferred", "unknown"}


@dataclass
class FieldValue:
    value: Any
    provenance: str
    confidence: float | None = None
    evidence: str = ""

    def validate(self, path: str) -> list[str]:
        errors: list[str] = []
        if self.provenance not in VALID_PROVENANCE:
            errors.append(f"{path}.provenance must be one of {sorted(VALID_PROVENANCE)}")
        if self.confidence is not None and not 0.0 <= self.confidence <= 1.0:
            errors.append(f"{path}.confidence must be between 0 and 1")
        if self.provenance == "unknown" and self.value not in (None, "", [], {}):
            errors.append(f"{path}.value must be empty when provenance is unknown")
        return errors


@dataclass
class AnalysisRecord:
    image_id: str
    image_path: str
    image_sha256: str
    model: str
    prompt_version: str
    processing_seconds: float
    technical: dict[str, FieldValue]
    visual: dict[str, FieldValue]
    tags: dict[str, list[str]] = field(default_factory=dict)
    notes: str = ""

    def validate(self) -> list[str]:
        errors: list[str] = []
        for group_name, group in (("technical", self.technical), ("visual", self.visual)):
            for name, field in group.items():
                errors.extend(field.validate(f"{group_name}.{name}"))
        if self.processing_seconds < 0:
            errors.append("processing_seconds cannot be negative")
        return errors

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2, ensure_ascii=False)
