import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from atlas_lab.technical import detect_contact_sheet, hamming


class TechnicalTests(unittest.TestCase):
    def test_hash_distance(self):
        self.assertEqual(hamming("0101", "0111"), 1)

    def test_contact_sheet_grid_is_detected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "grid.png"
            image = Image.new("L", (180, 180), 255)
            draw = ImageDraw.Draw(image)
            for y in (10, 90):
                for x in (10, 90):
                    draw.rectangle((x, y, x + 65, y + 65), fill=40)
            image.save(path)
            self.assertTrue(detect_contact_sheet(path))


if __name__ == "__main__":
    unittest.main()
