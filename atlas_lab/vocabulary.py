from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


VALID_CARDINALITY = {"single", "multi"}


def load_vocabulary(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_vocabulary(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not data.get("name") or not data.get("version"):
        errors.append("name and version are required")
    categories = data.get("categories")
    if not isinstance(categories, dict) or not categories:
        return errors + ["categories must be a non-empty object"]
    for category, spec in categories.items():
        if spec.get("cardinality") not in VALID_CARDINALITY:
            errors.append(f"{category}.cardinality must be single or multi")
        terms = spec.get("terms")
        if not isinstance(terms, list) or not terms:
            errors.append(f"{category}.terms must be a non-empty list")
            continue
        ids: set[str] = set()
        aliases: set[str] = set()
        for index, term in enumerate(terms):
            prefix = f"{category}.terms[{index}]"
            for key in ("id", "label", "aliases", "definition"):
                if key not in term:
                    errors.append(f"{prefix}.{key} is required")
            term_id = term.get("id", "")
            if term_id in ids:
                errors.append(f"{prefix}.id duplicates {term_id}")
            ids.add(term_id)
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", term_id):
                errors.append(f"{prefix}.id must be kebab-case: {term_id}")
            for alias in term.get("aliases", []):
                normalized = normalize_text(alias)
                if normalized in aliases:
                    errors.append(f"{prefix}.aliases duplicates {alias}")
                aliases.add(normalized)
    return errors


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower().replace("_", "-")).replace("–", "-")


def normalize_term(data: dict[str, Any], category: str, value: str) -> str | None:
    """Return the canonical term id for an id, label or alias."""
    spec = data.get("categories", {}).get(category, {})
    wanted = normalize_text(value)
    for term in spec.get("terms", []):
        candidates = [term["id"], term["label"], *term.get("aliases", [])]
        if wanted in {normalize_text(candidate) for candidate in candidates}:
            return term["id"]
    return None


def canonical_terms(data: dict[str, Any], category: str) -> list[str]:
    return [term["id"] for term in data.get("categories", {}).get(category, {}).get("terms", [])]
