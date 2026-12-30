import unittest
from bins import balances, received


class TestBins(unittest.TestCase):
    def test_received(self):
        events = [('in','A',2), ('adjust','A',7), ('in','a',9), ('in','A',1)]
        before = list(events)
        self.assertEqual(received(events, 'A'), 3)
        self.assertEqual(received(events, 'a'), 9)
        self.assertEqual(received(events, 'missing'), 0)
        self.assertEqual(received([], 'A'), 0)
        self.assertEqual(events, before)

    def test_receipts_and_unknown(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        self.assertEqual(balances(events), {'A':3, 'a':9})

    def test_empty(self):
        self.assertEqual(balances([]), {})
