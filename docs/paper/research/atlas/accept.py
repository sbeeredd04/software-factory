# run: python3 -B -m unittest -q test_route_acceptance
# at: test_route_acceptance.py
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class TestRoute(unittest.TestCase):
    def test_walk(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "guide.json"
            names = ["East", "East", "West"]
            rows = [{"id": str(i), "title": "Art", "gallery": g} for i, g in enumerate(names)]
            path.write_text(json.dumps(rows), encoding="utf-8")
            for mode, expected in (("stops", "East\nWest\n"), ("count", "works=3 galleries=2\n")):
                with self.subTest(mode=mode):
                    got = subprocess.check_output([sys.executable, "-B", "atlas.py", mode, path])
                    self.assertEqual(got, expected.encode())
