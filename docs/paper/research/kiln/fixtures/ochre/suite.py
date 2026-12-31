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

    def test_board_shows_finishes_in_order_without_refire(self):
        self.assertEqual(report("board"), "B07 bisque 3\nG12 glaze 2\n")

    def test_count_includes_refire_jobs_and_pieces(self):
        self.assertEqual(report("count"), "jobs=3 pieces=7\n")

    def test_board_keeps_other_historical_finishes(self):
        queue = [{"id": "L02", "finish": "luster", "pieces": 4}]
        self.assertEqual(list(studio.board(queue)), ["L02 luster 4"])

    def test_reports_leave_saved_queue_unchanged(self):
        saved = ARCHIVE.read_bytes()
        for name in ("board", "count"):
            with self.subTest(report=name):
                report(name)
                self.assertEqual(ARCHIVE.read_bytes(), saved)

    def test_empty_queue(self):
        self.assertEqual(list(studio.board([])), [])
        self.assertEqual(studio.count([]), "jobs=0 pieces=0")


if __name__ == "__main__":
    unittest.main()
