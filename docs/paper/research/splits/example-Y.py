# run: python3 -B -m unittest -q test_credit_example.py
# at: test_credit_example.py
import unittest

import clock
from integrations import feed, tower
from journal import journal
from results import badges, board, cutoff, winner


class CreditExample(unittest.TestCase):
    def test_credited_finishers(self):
        rows = [
            dict(bib='7', start=50, finish=51, penalty=0),
            dict(bib='03', start=60, finish=65, penalty=2, credit=9),
            dict(bib='21', start=30, finish=1830, penalty=4, credit=4),
        ]
        self.assertEqual(winner(rows), ['03'])
        self.assertEqual(board(rows), ['03 0', '7 1', '21 1800'])
        self.assertEqual(badges(rows), ['7 1', '03 0', '21 1800'])
        self.assertEqual(cutoff(rows), ['3'])
        self.assertEqual(clock.official(rows[1]), 0)
        self.assertEqual(clock.reading(rows[1]), 65)
        self.assertEqual(journal(rows), ['03+2', '21+4'])
        for report in (feed, tower):
            self.assertEqual(report(rows), ['7 51', '03 65', '21 1830'])
