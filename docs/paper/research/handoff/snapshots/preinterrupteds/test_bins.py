import unittest
from bins import balances, received


class TestBins(unittest.TestCase):
    def test_receipts_and_unknown(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        self.assertEqual(balances(events), {'A':3, 'a':9})

    def test_empty(self):
        self.assertEqual(balances([]), {})


class TestReceived(unittest.TestCase):
    def test_exact_sku_receipts_only(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        before = list(events)
        self.assertEqual(received(events, 'A'), 3)
        self.assertEqual(received(events, 'a'), 9)
        self.assertEqual(events, before)

    def test_missing_sku_is_zero(self):
        self.assertEqual(received([], 'A'), 0)
        self.assertEqual(received([('adjust','A',7)], 'A'), 0)
