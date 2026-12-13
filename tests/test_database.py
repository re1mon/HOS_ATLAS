import tempfile
import unittest
from pathlib import Path

from atlas_lab.backends import MockBackend
from atlas_lab.database import AtlasDatabase
from atlas_lab.image_metrics import measure_image, sha256_file
from atlas_lab.run_lab import build_record


class DatabaseTests(unittest.TestCase):
    def test_scan_job_complete_and_resume_state(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            image = root / "sample.ppm"
            image.write_text("P3\n2 1\n255\n255 0 0 0 0 255\n", encoding="ascii")
            db = AtlasDatabase(root / "atlas.sqlite")
            digest = sha256_file(image)
            db.upsert_image(digest, image, measure_image(image))
            backend = MockBackend()
            db.ensure_job(digest, backend.name, "vision-lab-v2")
            jobs = db.pending_jobs(backend.name, "vision-lab-v2")
            self.assertEqual(len(jobs), 1)
            db.mark_running(jobs[0]["id"])
            record = build_record(image, root / "output", backend)
            db.complete(jobs[0]["id"], record)
            self.assertEqual(db.summary()["analyses"], 1)
            self.assertEqual(len(db.pending_jobs(backend.name, "vision-lab-v2")), 0)
            db.close()


if __name__ == "__main__":
    unittest.main()
