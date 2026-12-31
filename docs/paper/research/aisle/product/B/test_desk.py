import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class DeskTests(unittest.TestCase):
    def report(self, command, screenings):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "box office.json"
            export = json.dumps(screenings, ensure_ascii=False, indent=2).encode("utf-8")
            path.write_bytes(export)
            result = subprocess.run(
                [sys.executable, "-B", Path(__file__).with_name("desk.py"), command, path],
                capture_output=True,
                check=True,
            )
            self.assertEqual(path.read_bytes(), export)
            return result.stdout.decode("utf-8")

    def test_sales_in_export_order(self):
        screenings = [
            {
                "hall": "Gallery É",
                "capacity": 30,
                "sales": [
                    {"kind": "paid", "qty": 3},
                    {"kind": "pass", "qty": 1},
                    {"kind": "voucher", "qty": 4},
                    {"kind": "void", "qty": 2},
                    {"kind": "paid", "qty": 5},
                ],
            },
            {"hall": "007", "capacity": 10, "sales": []},
        ]
        self.assertEqual(self.report("sales", screenings), "Gallery É\t8\n007\t0\n")

    def test_standby_in_export_order(self):
        screenings = [
            {
                "hall": " Gallery É ",
                "capacity": 20,
                "sales": [
                    {"kind": "paid", "qty": 3},
                    {"kind": "pass", "qty": 2},
                    {"kind": "voucher", "qty": 4},
                    {"kind": "void", "qty": 1},
                    {"kind": "paid", "qty": 5},
                ],
            },
            {"hall": "Full", "capacity": 2, "sales": [{"kind": "voucher", "qty": 2}]},
            {"hall": "Over", "capacity": 1, "sales": [{"kind": "pass", "qty": 2}]},
            {"hall": "007", "capacity": 10, "sales": []},
        ]
        self.assertEqual(self.report("standby", screenings), " Gallery É \t6\n007\t10\n")

    def test_empty_export(self):
        self.assertEqual(self.report("sales", []), "")
        self.assertEqual(self.report("standby", []), "")
