import unittest

from atlas_lab.production import empty_payload, make_unresolved, validate_payload, validate_record


class ProductionTests(unittest.TestCase):
    def test_empty_payload_is_explicitly_unknown(self):
        payload = empty_payload()
        self.assertEqual(validate_payload(payload), [])
        self.assertEqual(payload["camera_models"]["scope"], "shot")

    def test_verified_data_requires_evidence_and_source(self):
        payload = empty_payload()
        payload["director"] = {"value": "A Director", "provenance": "verified", "scope": "film"}
        errors = validate_payload(payload)
        self.assertTrue(any("evidence" in error for error in errors))
        self.assertTrue(any("source_url" in error for error in errors))

    def test_unresolved_record_is_safe(self):
        record = make_unresolved("abc")
        self.assertEqual(validate_record(record), [])


if __name__ == "__main__":
    unittest.main()
