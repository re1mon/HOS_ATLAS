import json
import tempfile
import unittest
from pathlib import Path

from atlas_lab.harvest import build_manifest


class LaterPhaseTests(unittest.TestCase):
    def test_harvest_manifest_is_non_destructive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            image = root / "sample.ppm"
            image.write_text("P3\n1 1\n255\n255 0 0\n", encoding="ascii")
            manifest = build_manifest(root)
            self.assertEqual(len(manifest["files"]), 1)
            self.assertEqual(manifest["copied"], 0)
            self.assertEqual(manifest["moved"], 0)


if __name__ == "__main__":
    unittest.main()
