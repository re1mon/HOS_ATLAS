import unittest
from pathlib import Path
import tempfile

from atlas_lab.similarity import signature, score


class SimilarityTests(unittest.TestCase):
    def test_same_image_scores_one(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.ppm"
            path.write_text("P3\n2 1\n255\n255 0 0 255 0 0\n", encoding="ascii")
            item = {"signature": signature(path), "tags": ["warm"]}
            self.assertEqual(score(item, item), 1.0)


if __name__ == "__main__":
    unittest.main()
