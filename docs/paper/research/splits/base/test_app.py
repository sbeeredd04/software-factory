"""Regression checks for desk reports."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RACE = Path(__file__).with_name("race.py")


class DeskTests(unittest.TestCase):
    def report(self, mode, rows):
        with tempfile.TemporaryDirectory() as directory:
            scans = Path(directory) / "scans.json"
            scans.write_text(json.dumps(rows), encoding="utf-8")
            return subprocess.check_output(
                [sys.executable, "-B", str(RACE), mode, str(scans)], text=True
            )

    def test_mass_start_board_and_winner(self):
        rows = [
            {"bib": "04", "start": 0, "finish": 1550, "penalty": 0},
            {"bib": "8", "start": 0, "finish": 1410, "penalty": 0},
            {"bib": "15", "start": 0, "finish": 1410, "penalty": 0},
        ]
        self.assertEqual(self.report("board", rows), "15 1410\n8 1410\n04 1550\n")
        self.assertEqual(self.report("winner", rows), "15\n")

    def test_mass_start_badges_and_cutoff(self):
        rows = [
            {"bib": "52", "start": 0, "finish": 1801, "penalty": 0},
            {"bib": "09", "start": 0, "finish": 1800, "penalty": 0},
        ]
        self.assertEqual(self.report("badges", rows), "52 1801\n09 1800\n")
        self.assertEqual(self.report("cutoff", rows), "1\n")

    def test_tower_announces_gun_time_for_later_waves(self):
        rows = [
            {"bib": "31", "start": 0, "finish": 1360, "penalty": 0},
            {"bib": "006", "start": 90, "finish": 1402, "penalty": 12},
        ]
        self.assertEqual(self.report("tower", rows), "31 1360\n006 1402\n")

    def test_journal_skips_clean_runs(self):
        rows = [
            {"bib": "71", "start": 0, "finish": 1532, "penalty": 0},
            {"bib": "28", "start": 0, "finish": 1601, "penalty": 10},
        ]
        self.assertEqual(self.report("journal", rows), "28+10\n")

    def test_no_finishers(self):
        for mode in ("board", "badges", "feed", "tower", "journal", "winner", "cutoff"):
            with self.subTest(mode=mode):
                expected = {"winner": "NONE\n", "cutoff": "0\n"}.get(mode, "")
                self.assertEqual(self.report(mode, []), expected)


if __name__ == "__main__":
    unittest.main()
