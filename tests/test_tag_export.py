import json
import tempfile
import unittest
from pathlib import Path

from atlas_lab.database import AtlasDatabase
from atlas_lab.models import AnalysisRecord, FieldValue
from atlas_lab.tag_export import export_tag_manifest


class TagExportTests(unittest.TestCase):
    def test_selects_requested_current_run_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            database = root / "atlas.sqlite"
            image = root / "sample.ppm"
            image.write_text("P3\n1 1\n255\n255 0 0\n", encoding="ascii")
            db = AtlasDatabase(database)
            digest = "a" * 64
            db.upsert_image(digest, image, {"file_size_bytes": image.stat().st_size, "width": 1, "height": 1, "format": "ppm"})
            for prompt, tag in (("old", "old-tag"), ("current", "clear")):
                record = AnalysisRecord(
                    image_id=digest[:16], image_path=str(image), image_sha256=digest,
                    model="test-model", prompt_version=prompt, processing_seconds=0.1,
                    technical={"width": FieldValue(1, "measured")},
                    visual={}, tags={"shape_hierarchy": [tag]},
                )
                db.ensure_job(digest, record.model, prompt)
                job = db.connection.execute("select id from jobs where image_sha256=? and prompt_version=?", (digest, prompt)).fetchone()
                db.mark_running(job[0])
                db.complete(job[0], record)
            db.close()
            destination = root / "tags.json"
            payload = export_tag_manifest(database, destination, "test-model", "current")
            self.assertEqual(payload["image_count"], 1)
            self.assertEqual(payload["items"][0]["tag_ids"], ["shape_hierarchy:clear"])
            self.assertEqual(json.loads(destination.read_text())["tag_count"], 1)


if __name__ == "__main__":
    unittest.main()
