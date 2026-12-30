import unittest
from bins import balances, rejected


class TestBins(unittest.TestCase):
    def test_receipts_and_unknown(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        self.assertEqual(balances(events), {'A':3, 'a':9})

    def test_empty(self):
        self.assertEqual(balances([]), {})

    def test_withdrawal_reduces_stock_and_zero_is_absent(self):
        events = [('in','A',3), ('out','A',1), ('in','a',2), ('out','a',2)]
        self.assertEqual(balances(events), {'A':2})

    def test_overdraw_is_rejected_whole_and_processing_continues(self):
        events = [('in','A',2), ('out','A',3), ('out','A',1), ('out','B',1)]
        self.assertEqual(balances(events), {'A':1})

    def test_no_borrowing_against_later_receipt(self):
        events = [('out','A',2), ('in','A',5)]
        self.assertEqual(balances(events), {'A':5})

    def test_rejected_positions_are_zero_based_and_in_input_order(self):
        events = [('out','A',1), ('in','A',2), ('adjust','A',9), ('out','A',3),
                  ('out','A',2), ('out','A',1)]
        self.assertEqual(rejected(events), [0, 3, 5])
        self.assertEqual(balances(events), {})

    def test_nothing_rejected(self):
        self.assertEqual(rejected([]), [])
        self.assertEqual(rejected([('in','A',1), ('out','A',1), ('adjust','A',5)]), [])

    def test_input_is_not_mutated(self):
        events = [('in','A',1), ('out','A',2)]
        balances(events)
        self.assertEqual(events, [('in','A',1), ('out','A',2)])
