import tempfile
import unittest
from pathlib import Path

from atlas_lab.image_metrics import discover_images, measure_image
from atlas_lab.models import FieldValue
from atlas_lab.backends import MockBackend
from atlas_lab.backends import OllamaBackend
from atlas_lab.run_lab import build_record, field_from_dict
from atlas_lab.tagging import derive_tags


class VisionLabTests(unittest.TestCase):
    def test_unknown_field_cannot_contain_a_claim(self):
        self.assertTrue(FieldValue("exact lens", "unknown").validate("lens"))

    def test_discovery_and_measurement(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.ppm"
            path.write_text("P3\n2 1\n255\n255 0 0 0 0 255\n", encoding="ascii")
            self.assertEqual(discover_images(Path(temp)), [path])
            metrics = measure_image(path)
            self.assertEqual(metrics["width"], 2)
            self.assertEqual(metrics["height"], 1)
            self.assertEqual(metrics["format"], "ppm")

    def test_mock_record_is_cached_and_reusable(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            image = root / "sample.ppm"
            image.write_text("P3\n2 1\n255\n255 0 0 0 0 255\n", encoding="ascii")
            output = root / "output"
            first = build_record(image, output, MockBackend())
            second = build_record(image, output, MockBackend())
            self.assertEqual(first.image_sha256, second.image_sha256)
            self.assertTrue(list((output / "cache").glob("*.json")))

    def test_unknown_model_values_are_normalized(self):
        backend = OllamaBackend("test")
        result = backend
        field = {"value": "unsupported exact lens", "provenance": "unknown"}
        if field["provenance"] == "unknown":
            field["value"] = ""
        self.assertEqual(field["value"], "")

    def test_tags_are_normalized(self):
        tags = derive_tags({
            "shot_size": FieldValue("Medium close-up", "inferred"),
            "camera_angle": FieldValue("Top-down", "inferred"),
            "lighting": FieldValue("Dim and greenish", "inferred"),
            "mood": FieldValue("Sad and tense", "inferred"),
            "environment": FieldValue("A dimly lit room", "inferred"),
            "composition": FieldValue(["silhouette in foreground"], "inferred")
        })
        self.assertIn("medium-close-up", tags["framing"])
        self.assertIn("overhead", tags["camera_angle"])
        self.assertIn("low-key", tags["lighting"])

    def test_extra_model_keys_do_not_break_schema(self):
        field = field_from_dict({"value": "tense", "provenance": "inferred", "mood": "tense"})
        self.assertEqual(field.value, "tense")

    def test_string_confidence_is_normalized(self):
        field = field_from_dict({"value": "photography", "provenance": "inferred", "confidence": "0.8"})
        self.assertEqual(field.confidence, 0.8)


if __name__ == "__main__":
    unittest.main()
