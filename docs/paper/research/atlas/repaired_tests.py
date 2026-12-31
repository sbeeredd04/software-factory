import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class AtlasTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.collection = Path(folder.name) / "tour.json"
        works = [
            {"id": "001", "title": "Oak", "gallery": "East"},
            {"id": "002", "title": "Café", "gallery": "East"},
            {"id": "003", "title": "River", "gallery": "West"},
        ]
        self.collection.write_text(json.dumps(works, ensure_ascii=False), encoding="utf-8")

    def display(self, command):
        app = Path(__file__).with_name("atlas.py")
        return subprocess.check_output(
            [sys.executable, "-B", app, command, self.collection], encoding="utf-8"
        )

    def test_stops(self):
        self.assertEqual(self.display("stops"), "East\nWest\n")

    def test_return_visit_keeps_first_stop_and_all_labels(self):
        works = [
            {"id": "003", "title": "River", "gallery": "West"},
            {"id": "001", "title": "Oak", "gallery": "East"},
            {"id": "002", "title": "Café", "gallery": "West"},
        ]
        original = json.dumps(works, ensure_ascii=False).encode("utf-8")
        self.collection.write_bytes(original)
        for command, expected in (
            ("stops", "West\nEast\n"),
            ("count", "works=3 galleries=2\n"),
            ("labels", "003 | River\n001 | Oak\n002 | Café\n"),
        ):
            with self.subTest(command=command):
                self.assertEqual(self.display(command), expected)
                self.assertEqual(self.collection.read_bytes(), original)

    def test_count(self):
        self.assertEqual(self.display("count"), "works=3 galleries=2\n")

    def test_labels(self):
        self.assertEqual(self.display("labels"), "001 | Oak\n002 | Café\n003 | River\n")


if __name__ == "__main__":
    unittest.main()
