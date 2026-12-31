import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class DepotTests(unittest.TestCase):
    def run_command(self, command, rows):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "lots.json"
            data = json.dumps(rows).encode("utf-8")
            source.write_bytes(data)
            result = subprocess.run(
                [sys.executable, "-B", Path(__file__).with_name("depot.py"), command, source],
                capture_output=True,
                check=True,
                encoding="utf-8",
            )
            self.assertEqual(source.read_bytes(), data)
            self.assertEqual(result.stderr, "")
            return result.stdout

    def test_empty_receipt(self):
        self.assertEqual(self.run_command("receipt", []), "lots=0 crates=0\n")

    def test_dispatch_receipt(self):
        rows = [
            {"id": "pear", "quantity": 5, "status": "ready"},
            {"id": "apple", "quantity": 0, "status": "cancelled"},
            {"id": "plum", "quantity": 7, "status": "ready"},
        ]
        self.assertEqual(self.run_command("receipt", rows), "lots=3 crates=12\n")

    def test_tag_order(self):
        rows = [
            {"id": "pear", "quantity": 2, "status": "cancelled"},
            {"id": "apple", "quantity": 3, "status": "ready"},
        ]
        self.assertEqual(self.run_command("tags", rows), "pear\napple\n")
