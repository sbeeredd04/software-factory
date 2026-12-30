import unittest
import bins
from bins import balances


class TestBins(unittest.TestCase):
    def test_receipts_and_unknown(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        self.assertEqual(balances(events), {'A':3, 'a':9})

    def test_empty(self):
        self.assertEqual(balances([]), {})

    def test_received(self):
        events = [('in','A',2), ('adjust','A',7), ('in','a',9), ('in','A',1)]
        before = list(events)
        self.assertEqual(bins.received(events, 'A'), 3)
        self.assertEqual(bins.received(events, 'a'), 9)
        self.assertEqual(bins.received(events, 'missing'), 0)
        self.assertEqual(bins.received([], 'A'), 0)
        self.assertEqual(events, before)
