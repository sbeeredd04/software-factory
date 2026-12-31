# run: python3 -B -m unittest -q test_credits_example.py
# at: test_credits_example.py
import unittest

from integrations import feed, tower
from journal import journal
from results import board, winner


class CreditExample(unittest.TestCase):
    def test_credit_ties_at_zero(self):
        rows = [
            dict(bib='8', start=45, finish=45, penalty=0),
            dict(bib='007', start=45, finish=48, penalty=6, credit=10),
        ]
        self.assertEqual(winner(rows), ['007'])
        self.assertEqual(board(rows), ['007 0', '8 0'])
        self.assertEqual(feed(rows), ['8 0', '007 0'])
        self.assertEqual(tower(rows), ['8 45', '007 48'])
        self.assertEqual(journal(rows), ['007+6'])
