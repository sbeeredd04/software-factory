import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class ConcertCommands(unittest.TestCase):
    def run_command(self, script, shows):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "concerts.json"
            source.write_text(json.dumps(shows), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", Path(__file__).with_name(script), source],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.stderr, "")
            return result.stdout

    def test_program_lists_shows_in_file_order(self):
        shows = [
            {
                "show": "Matinee",
                "capacity": 10,
                "parties": [
                    {"state": "booked", "size": 3},
                    {"state": "cancelled", "size": 1},
                ],
            },
            {"show": "Evening Concert", "capacity": 25, "parties": []},
        ]
        self.assertEqual(self.run_command("program.py", shows), "Matinee\nEvening Concert\n")

    def test_receipt_counts_all_shows(self):
        shows = [
            {"show": "Prelude", "capacity": 12, "parties": []},
            {"show": "Finale", "capacity": 8, "parties": [{"state": "booked", "size": 4}]},
        ]
        self.assertEqual(self.run_command("receipt.py", shows), "shows=2\n")

    def test_empty_schedule(self):
        self.assertEqual(self.run_command("program.py", []), "")
        self.assertEqual(self.run_command("receipt.py", []), "shows=0\n")


if __name__ == "__main__":
    unittest.main()
