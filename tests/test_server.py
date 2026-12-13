import json
import tempfile
import unittest
from pathlib import Path

from atlas_lab.server import cleanup_orphaned_eagle_cache


class ServerTests(unittest.TestCase):
    def test_cleanup_removes_only_missing_eagle_sources(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            cache = root / "output" / "eagle_on_demand" / "cache"
            records = root / "output" / "eagle_on_demand" / "json"
            cache.mkdir(parents=True)
            records.mkdir(parents=True)
            valid_source = root / "valid.jpg"
            valid_source.write_bytes(b"fixture")
            valid = {"image_id": "valid", "image_path": str(valid_source)}
            orphan = {"image_id": "orphan", "image_path": str(root / "removed.jpg")}
            (cache / "valid.json").write_text(json.dumps(valid), encoding="utf-8")
            (cache / "orphan.json").write_text(json.dumps(orphan), encoding="utf-8")
            (records / "orphan.json").write_text(json.dumps(orphan), encoding="utf-8")

            self.assertEqual(cleanup_orphaned_eagle_cache(root / "output"), 1)
            self.assertTrue((cache / "valid.json").exists())
            self.assertFalse((cache / "orphan.json").exists())
            self.assertFalse((records / "orphan.json").exists())

    def test_cleanup_relinks_cache_when_same_image_moves(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            cache = root / "output" / "eagle_on_demand" / "cache"
            records = root / "output" / "eagle_on_demand" / "json"
            cache.mkdir(parents=True)
            records.mkdir(parents=True)
            old_source = root / "old.jpg"
            new_source = root / "new.jpg"
            old_source.write_bytes(b"same image bytes")
            image_hash = __import__("hashlib").sha256(old_source.read_bytes()).hexdigest()
            old_source.unlink()
            cached = {"image_id": "moved", "image_path": str(old_source), "image_sha256": image_hash, "tags": {}}
            (cache / "moved.json").write_text(json.dumps(cached), encoding="utf-8")
            (records / "moved.json").write_text(json.dumps(cached), encoding="utf-8")
            new_source.write_bytes(b"same image bytes")

            self.assertEqual(cleanup_orphaned_eagle_cache(root / "output", [new_source]), 0)
            self.assertTrue((cache / "moved.json").exists())
            self.assertEqual(json.loads((cache / "moved.json").read_text())["image_path"], str(new_source))

if __name__ == "__main__":
    unittest.main()
