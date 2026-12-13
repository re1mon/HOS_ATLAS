import unittest

from atlas_lab.eagle import build_write_plan


class EagleTests(unittest.TestCase):
    def test_unverified_records_never_create_write_operations(self):
        plan = build_write_plan([{"image_sha256": "abc", "status": "unresolved"}])
        self.assertFalse(plan["write_enabled"])
        self.assertEqual(plan["operations"], [])

    def test_verified_records_only_create_review_operations(self):
        plan = build_write_plan([{"image_sha256": "abc", "status": "verified"}])
        self.assertFalse(plan["write_enabled"])
        self.assertEqual(plan["operations"][0]["operation"], "review-before-update")


if __name__ == "__main__":
    unittest.main()
