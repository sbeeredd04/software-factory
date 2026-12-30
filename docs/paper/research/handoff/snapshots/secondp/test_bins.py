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

    def test_move_transfers_stock_and_emptied_source_is_absent(self):
        events = [('in','A',3), ('in','B',1), ('move',('A','B'),2)]
        self.assertEqual(balances(events), {'A':1, 'B':3})
        events.append(('move',('A','C'),1))
        self.assertEqual(balances(events), {'B':3, 'C':1})
        self.assertEqual(rejected(events), [])

    def test_overdraw_move_changes_neither_sku_and_processing_continues(self):
        events = [('in','A',2), ('move',('A','B'),3), ('move',('A','B'),1)]
        self.assertEqual(balances(events), {'A':1, 'B':1})
        self.assertEqual(rejected(events), [1])

    def test_move_does_not_borrow_against_later_receipt(self):
        events = [('move',('A','B'),1), ('in','A',1)]
        self.assertEqual(balances(events), {'A':1})
        self.assertEqual(rejected(events), [0])

    def test_moved_stock_can_be_debited_and_report_covers_both_kinds(self):
        events = [('in','A',2), ('move',('A','B'),2), ('out','A',1),
                  ('out','B',2), ('move',('B','A'),1)]
        self.assertEqual(balances(events), {})
        self.assertEqual(rejected(events), [2, 4])

    def test_input_is_not_mutated(self):
        events = [('in','A',1), ('out','A',2)]
        balances(events)
        self.assertEqual(events, [('in','A',1), ('out','A',2)])
