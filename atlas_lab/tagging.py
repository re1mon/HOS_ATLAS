from __future__ import annotations

from typing import Any
from pathlib import Path
import json

from .vocabulary import load_vocabulary, normalize_term


_DEFAULT_VOCABULARY = None


def default_vocabulary() -> dict:
    global _DEFAULT_VOCABULARY
    if _DEFAULT_VOCABULARY is None:
        path = Path(__file__).resolve().parent.parent / "vocabulary" / "atlas_cinematic_v2.json"
        _DEFAULT_VOCABULARY = load_vocabulary(path)
    return _DEFAULT_VOCABULARY


def canonicalize_tags(tags: dict[str, list[str]], vocabulary: dict | None = None) -> dict[str, list[str]]:
    vocabulary = vocabulary or default_vocabulary()
    result: dict[str, list[str]] = {}
    for category, values in tags.items():
        canonical = []
        for value in values:
            normalized = normalize_term(vocabulary, category, value)
            if normalized:
                canonical.append(normalized)
        result[category] = sorted(set(canonical))
    return result


def _value(fields: dict[str, Any], name: str) -> str:
    field = fields.get(name)
    value = field.get("value", field) if isinstance(field, dict) else getattr(field, "value", field)
    if isinstance(value, list):
        return " ".join(str(item) for item in value)
    return str(value or "")


def _matches(text: str, mapping: dict[str, str]) -> list[str]:
    lowered = text.lower()
    return sorted({tag for phrase, tag in mapping.items() if phrase in lowered})


def _single_match(text: str, mapping: dict[str, str]) -> list[str]:
    lowered = text.lower().strip()
    return [mapping[lowered]] if lowered in mapping else []


def _framing(text: str) -> list[str]:
    lowered = text.lower()
    if "extreme wide" in lowered:
        return ["extreme-wide"]
    if "medium close-up" in lowered or "medium close up" in lowered:
        return ["medium-close-up"]
    if "extreme close-up" in lowered or "extreme close up" in lowered:
        return ["extreme-close-up"]
    if "close-up" in lowered or "close up" in lowered:
        return ["close-up"]
    if "wide" in lowered:
        return ["wide"]
    if "medium" in lowered:
        return ["medium"]
    return []


def derive_tags(visual: dict[str, Any], vocabulary: dict | None = None) -> dict[str, list[str]]:
    """Normalize free-form model fields into an independent ATLAS vocabulary."""
    all_text = " ".join(
        " ".join(part for part in (_value(visual, key), _evidence(visual.get(key))) if part)
        for key in visual
    )
    framing_value = _value(visual, "framing") or _value(visual, "shot_size")
    major_key_value = _value(visual, "major_key")
    minor_key_value = _value(visual, "minor_key")
    tags = {
        "framing": _framing(framing_value),
        "camera_angle": _matches(_value(visual, "camera_angle"), {
            "over-the-shoulder": "over-the-shoulder", "top-down": "overhead",
            "overhead": "overhead", "low angle": "low-angle", "low-angle": "low-angle",
            "high angle": "high-angle", "high-angle": "high-angle",
            "frontal": "eye-level", "eye-level": "eye-level", "side view": "profile",
            "profile": "profile", "oblique": "oblique"
        }),
        "environment": _matches(_value(visual, "environment"), {
            "room": "interior", "floor": "interior", "car": "interior", "field": "rural",
            "sky": "exterior", "outdoor": "exterior", "space": "space", "desert": "desert"
        }),
        "lighting": _matches(_value(visual, "lighting"), {
            "overcast": "overcast", "natural": "natural", "dim": "low-key",
            "low": "low-key", "low-key": "low-key", "high-key": "high-key",
            "warm": "warm", "greenish": "cool", "diffused": "soft",
            "soft": "soft", "hard": "hard", "backlight": "backlight", "back-lit": "backlight",
            "side light": "side-light", "side-light": "side-light", "top light": "top-light",
            "top-light": "top-light", "practical": "practical", "ambient": "ambient", "motivated": "motivated"
        }),
        "mood": _matches(_value(visual, "mood"), {
            "tense": "tense", "dramatic": "epic", "serious": "clinical",
            "contemplative": "isolated", "sad": "melancholic", "distress": "ominous",
            "neutral": "calm", "ominous": "ominous", "melancholic": "melancholic",
            "isolated": "isolated", "intimate": "intimate", "epic": "epic",
            "mysterious": "mysterious", "clinical": "clinical", "calm": "calm"
        }),
        "composition": _matches(_value(visual, "composition"), {
            "center": "centered", "symmetr": "symmetrical", "third": "rule-of-thirds",
            "negative space": "negative-space", "layered": "layered", "background": "layered",
            "diagonal": "diagonal", "leading line": "leading-lines", "leading-lines": "leading-lines",
            "silhouette": "silhouette", "window": "foreground-frame", "foreground-frame": "foreground-frame",
            "foreground frame": "foreground-frame"
        }),
        "shape_hierarchy": _single_match(_value(visual, "shape_hierarchy"), {
            "clear": "clear", "strong": "clear", "defined": "clear",
            "moderate": "moderate", "usable": "moderate", "some": "moderate",
            "unclear": "unclear", "weak": "unclear", "fragmented": "unclear"
        }),
        "lens_category": _matches(_value(visual, "lens_category"), {"fisheye": "fisheye", "ultra-wide": "ultra-wide", "ultrawide": "ultra-wide", "wide": "wide", "telephoto": "telephoto", "long": "long", "normal": "normal", "unknown": "unknown"}),
        "depth_of_field": _matches(_value(visual, "depth_of_field"), {"shallow": "shallow", "deep": "deep", "moderate": "moderate", "indeterminate": "indeterminate"}),
        "optical_effects": _matches(_value(visual, "optical_effects"), {"flare": "flare", "bloom": "bloom", "haze": "haze", "motion blur": "motion-blur", "bokeh": "bokeh", "anamorphic": "anamorphic-streak", "vignette": "vignette", "none": "none-visible"}),
        "media_type": _single_match(_value(visual, "media_type"), {
            "photography": "photography", "photo": "photography", "film frame": "film-frame", "film-frame": "film-frame",
            "television frame": "television-frame", "tv frame": "television-frame", "animation frame": "animation-frame",
            "concept art": "concept-art", "illustration": "illustration", "painting": "painting", "drawing": "drawing",
            "matte painting": "matte-painting", "3d render": "3d-render", "game screenshot": "game-screenshot",
            "graphic design": "graphic-design", "contact sheet": "contact-sheet", "thumbnail sheet": "contact-sheet"
        }),
        "art_medium": _single_match(_value(visual, "art_medium"), {
            "oil painting": "oil-painting", "oil-painting": "oil-painting", "acrylic": "acrylic", "watercolor": "watercolor", "gouache": "gouache",
            "ink": "ink", "pencil": "pencil", "charcoal": "charcoal", "collage": "collage", "digital painting": "digital-painting", "digital-painting": "digital-painting",
            "3d art": "3d-art", "3d-art": "3d-art", "mixed media": "mixed-media", "mixed-media": "mixed-media"
        }),
        "art_style": _matches(_value(visual, "art_style"), {
            "realistic": "realistic", "stylized": "stylized", "painterly": "painterly", "impressionistic": "impressionistic",
            "expressionistic": "expressionistic", "surreal": "surreal", "abstract": "abstract", "graphic": "graphic",
            "minimalist": "minimalist", "cartoon": "cartoon", "anime": "anime-manga", "manga": "anime-manga",
            "comic": "comic-book", "photorealistic": "photorealistic", "atmospheric concept art": "atmospheric-concept-art",
            "matte-painting style": "matte-painting-style", "matte painting style": "matte-painting-style"
        }),
        "materials_and_surface": _matches(all_text, {"wet": "wet", "metal": "metal", "concrete": "concrete", "glass": "glass", "wood": "wood", "fabric": "fabric", "dust": "dust", "smoke": "smoke", "foam": "foam"}),
        "color": _matches(all_text, {"warm": "warm", "cool": "cool", "neutral": "neutral", "monochrome": "monochrome", "muted": "muted", "desaturated": "desaturated", "high saturation": "high-saturation", "high contrast": "high-contrast", "low contrast": "low-contrast"}),
        # A previous model revision sometimes returned these single-choice
        # fields as a short list. Keep the first supported choice so one
        # image receives one major-key and one minor-key tag.
        "major_key": _single_match(major_key_value.split()[0] if major_key_value else "", {"low": "low", "medium": "medium", "high": "high"}),
        "minor_key": _single_match(minor_key_value.split()[0] if minor_key_value else "", {"low": "low", "medium": "medium", "high": "high"})
    }
    if "media_type" in visual and not tags["media_type"]:
        evidence_media = _matches(all_text, {
            "photograph": "photography", "photographic": "photography", "film frame": "film-frame",
            "movie frame": "film-frame", "television frame": "television-frame", "painting": "painting",
            "illustration": "illustration", "concept art": "concept-art", "3d render": "3d-render",
            # Posters and title cards are designed graphics, not film frames.
            # This also recovers the compact-model fallback, which often returns
            # evidence such as "Poster design with text and characters" while
            # leaving the structured media_type value blank.
            "poster design": "graphic-design", "movie poster": "graphic-design",
            "film poster": "graphic-design", "title card": "graphic-design",
            "poster": "graphic-design", "contact sheet": "contact-sheet", "thumbnail sheet": "contact-sheet",
            "grid of images": "contact-sheet", "image grid": "contact-sheet"
        })
        tags["media_type"] = evidence_media[:1] if evidence_media else ["unknown"]
    return canonicalize_tags(tags, vocabulary)


def _evidence(field: Any) -> str:
    if isinstance(field, dict):
        value = field.get("evidence", "")
    else:
        value = getattr(field, "evidence", "")
    if isinstance(value, list):
        return " ".join(str(item) for item in value)
    return str(value or "")


def add_face_contrast_tag(tags: dict[str, list[str]], face_lighting: dict[str, Any], vocabulary: dict | None = None) -> dict[str, list[str]]:
    if face_lighting.get("status") != "measured":
        return canonicalize_tags(tags, vocabulary)
    label_to_id = {
        "1:1": "one-to-one", "1.5:1": "one-point-five-to-one", "2:1": "two-to-one",
        "2.5:1": "two-point-five-to-one", "3:1": "three-to-one", "4:1": "four-to-one",
        "8:1": "eight-to-one", "16:1": "sixteen-to-one",
    }
    tags = dict(tags)
    tags["face_contrast_ratio"] = [label_to_id[face_lighting["production_ratio"]]] if face_lighting.get("production_ratio") in label_to_id else []
    return canonicalize_tags(tags, vocabulary)


def add_tonal_key_tags(tags: dict[str, list[str]], image_path: Path, vocabulary: dict | None = None) -> dict[str, list[str]]:
    from PIL import Image, ImageStat
    config = json.loads((Path(__file__).resolve().parent.parent / "config" / "tonal_key_thresholds.json").read_text(encoding="utf-8"))
    with Image.open(image_path) as image:
        gray = image.convert("L").resize((64, 64))
        stat = ImageStat.Stat(gray)
        mean_luminance = stat.mean[0]
        grayscale_std = stat.stddev[0]
    major = "low" if mean_luminance < config["major_key"]["low_below_mean_luminance"] else "high" if mean_luminance >= config["major_key"]["high_at_or_above_mean_luminance"] else "medium"
    minor = "low" if grayscale_std < config["minor_key"]["low_below_grayscale_std"] else "high" if grayscale_std >= config["minor_key"]["high_at_or_above_grayscale_std"] else "medium"
    result = dict(tags)
    result["major_key"] = [major]
    result["minor_key"] = [minor]
    return canonicalize_tags(result, vocabulary)
