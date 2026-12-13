import unittest
from pathlib import Path

from atlas_lab.vocabulary import load_vocabulary, normalize_term, validate_vocabulary
from atlas_lab.tagging import add_face_contrast_tag, canonicalize_tags, derive_tags


class VocabularyTests(unittest.TestCase):
    def setUp(self):
        self.data = load_vocabulary(Path("vocabulary/atlas_cinematic_v2.json"))

    def test_vocabulary_is_valid(self):
        self.assertEqual(validate_vocabulary(self.data), [])

    def test_aliases_normalize_to_canonical_ids(self):
        self.assertEqual(normalize_term(self.data, "framing", "MCU"), "medium-close-up")
        self.assertEqual(normalize_term(self.data, "lighting", "dim"), "low-key")
        self.assertEqual(normalize_term(self.data, "camera_angle", "top-down"), "overhead")

    def test_unknown_terms_are_not_invented(self):
        self.assertIsNone(normalize_term(self.data, "mood", "happy rainbow spaceship"))

    def test_normalized_tags_are_canonical_vocabulary_ids(self):
        tags = canonicalize_tags({"framing": ["medium-close-up"], "lighting": ["low-key"]}, self.data)
        self.assertEqual(tags, {"framing": ["medium-close-up"], "lighting": ["low-key"]})

    def test_complete_visual_analysis_fields_feed_canonical_tags(self):
        tags = derive_tags({
            "shot_size": {"value": "close-up"},
            "lighting": {"value": "hard side light"},
            "composition": {"value": ["negative space", "silhouette"]},
            "optical_effects": {"value": ["bokeh"]},
            "description": {"value": "wet concrete and shallow depth"},
        })
        self.assertIn("close-up", tags["framing"])
        self.assertIn("side-light", tags["lighting"])
        self.assertIn("negative-space", tags["composition"])
        self.assertIn("bokeh", tags["optical_effects"])
        self.assertIn("wet", tags["materials_and_surface"])

    def test_balanced_prompt_fields_feed_all_key_tags(self):
        tags = derive_tags({
            "framing": {"value": "medium"},
            "camera_angle": {"value": "profile"},
            "lighting": {"value": ["high-key", "motivated"]},
            "mood": {"value": ["mysterious", "melancholic"]},
            "composition": {"value": ["leading-lines", "foreground-frame"]},
            "lens_category": {"value": "unknown"},
            "major_key": {"value": "low"},
            "minor_key": {"value": "high"},
        })
        self.assertIn("medium", tags["framing"])
        self.assertIn("profile", tags["camera_angle"])
        self.assertEqual(tags["lighting"], ["high-key", "motivated"])
        self.assertEqual(tags["mood"], ["melancholic", "mysterious"])
        self.assertEqual(tags["composition"], ["foreground-frame", "leading-lines"])
        self.assertEqual(tags["lens_category"], ["unknown"])
        self.assertEqual(tags["major_key"], ["low"])
        self.assertEqual(tags["minor_key"], ["high"])

    def test_face_contrast_ratio_maps_to_canonical_tag(self):
        tags = add_face_contrast_tag({}, {"status": "measured", "production_ratio": "1.5:1"}, self.data)
        self.assertEqual(tags["face_contrast_ratio"], ["one-point-five-to-one"])

    def test_media_and_art_fields_feed_canonical_tags(self):
        tags = derive_tags({
            "media_type": {"value": "concept art"},
            "art_medium": {"value": "digital painting"},
            "art_style": {"value": ["atmospheric concept art", "painterly"]},
        })
        self.assertEqual(tags["media_type"], ["concept-art"])
        self.assertEqual(tags["art_medium"], ["digital-painting"])
        self.assertIn("atmospheric-concept-art", tags["art_style"])

    def test_unknown_media_is_explicit_but_unknown_art_details_are_not_tags(self):
        tags = derive_tags({
            "media_type": {"value": "", "provenance": "unknown"},
            "art_medium": {"value": "", "provenance": "unknown"},
            "art_style": {"value": [], "provenance": "unknown"},
        })
        self.assertEqual(tags["media_type"], ["unknown"])
        self.assertEqual(tags["art_medium"], [])
        self.assertEqual(tags["art_style"], [])

    def test_poster_evidence_recovers_graphic_design_media_type(self):
        tags = derive_tags({
            "media_type": {
                "value": "",
                "provenance": "unknown",
                "evidence": "Poster design with text and characters"
            }
        })
        self.assertEqual(tags["media_type"], ["graphic-design"])

    def test_explicit_visual_evidence_can_recover_missing_media_field(self):
        tags = derive_tags({
            "media_type": {"value": "", "provenance": "unknown", "evidence": "The image is a painting of a woman in a dark room."},
        })
        self.assertEqual(tags["media_type"], ["painting"])


if __name__ == "__main__":
    unittest.main()
