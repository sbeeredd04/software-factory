import subprocess
import sys
import unittest
from pathlib import Path

import studio


ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "archive" / "queue.json"


def report(name):
    return subprocess.check_output(
        [sys.executable, "-B", str(ROOT / "tickets.py"), name, str(ARCHIVE)],
        text=True,
    )


class TicketTests(unittest.TestCase):
    def test_reader_preserves_historical_finishes(self):
        tickets = studio.read_tickets(ARCHIVE)
        self.assertEqual([row["finish"] for row in tickets], ["bisque", "refire", "glaze"])

    def test_board_in_submission_order(self):
        self.assertEqual(report("board"), "B07 bisque 3\nR14 glaze 2\nG12 glaze 2\n")

    def test_board_only_maps_refire_for_display(self):
        tickets = [
            {"id": "R20", "finish": "refire", "pieces": 4},
            {"id": "S11", "finish": "salt", "pieces": 5},
        ]
        self.assertEqual(list(studio.board(tickets)), ["R20 glaze 4", "S11 salt 5"])
        self.assertEqual(tickets[0]["finish"], "refire")

    def test_reports_leave_saved_queue_unchanged(self):
        original = ARCHIVE.read_bytes()
        for name in ("board", "count"):
            with self.subTest(report=name):
                report(name)
                self.assertEqual(ARCHIVE.read_bytes(), original)

    def test_count_includes_every_job_and_piece(self):
        self.assertEqual(report("count"), "jobs=3 pieces=7\n")

    def test_empty_queue(self):
        self.assertEqual(list(studio.board([])), [])
        self.assertEqual(studio.count([]), "jobs=0 pieces=0")


if __name__ == "__main__":
    unittest.main()
