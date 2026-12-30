import unittest
from bins import balances, rejected


class TestBins(unittest.TestCase):
    def test_receipts_and_unknown(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        self.assertEqual(balances(events), {'A':3, 'a':9})

    def test_empty(self):
        self.assertEqual(balances([]), {})

    def test_withdrawal(self):
        self.assertEqual(balances([('in','A',5), ('out','A',2)]), {'A':3})

    def test_zero_is_absent_then_restockable(self):
        events = [('in','A',2), ('out','A',2)]
        self.assertEqual(balances(events), {})
        self.assertEqual(balances(events + [('in','A',1)]), {'A':1})

    def test_overdraw_rejected_whole_and_processing_continues(self):
        events = [('in','A',2), ('out','A',3), ('out','A',1)]
        self.assertEqual(balances(events), {'A':1})

    def test_no_borrowing_from_later_receipt(self):
        self.assertEqual(balances([('out','A',1), ('in','A',1)]), {'A':1})

    def test_skus_are_separate_and_case_sensitive(self):
        self.assertEqual(balances([('in','A',1), ('out','a',1)]), {'A':1})

    def test_input_not_mutated(self):
        events = [('in','A',1), ('out','A',2)]
        balances(events)
        rejected(events)
        self.assertEqual(events, [('in','A',1), ('out','A',2)])

    def test_rejected_positions_in_input_order(self):
        events = [('out','B',1), ('in','A',2), ('adjust','A',9),
                  ('out','A',3), ('out','A',2), ('out','A',1)]
        self.assertEqual(rejected(events), [0, 3, 5])
        self.assertEqual(balances(events), {})

    def test_nothing_rejected(self):
        self.assertEqual(rejected([]), [])
        events = [('in','A',1), ('out','A',1), ('adjust','A',5)]
        self.assertEqual(rejected(events), [])

    def test_one_shot_iterable(self):
        events = [('out','A',1), ('in','A',1)]
        self.assertEqual(rejected(iter(events)), [0])
        self.assertEqual(balances(iter(events)), dict(A=1))

    def test_move(self):
        events = [('in','A',5), ('in','B',1), ('move',('A','B'),2)]
        self.assertEqual(balances(events), dict(A=3, B=3))
        self.assertEqual(rejected(events), [])

    def test_move_all_stock_to_new_sku(self):
        events = [('in','A',2), ('move',('A','a'),2)]
        self.assertEqual(balances(events), dict(a=2))

    def test_overdrawn_move_changes_neither_sku_and_continues(self):
        events = [('in','A',2), ('in','B',1), ('move',('A','B'),3), ('out','A',2)]
        self.assertEqual(balances(events), dict(B=1))
        self.assertEqual(rejected(events), [2])

    def test_move_does_not_borrow_from_later_receipt(self):
        events = [('move',('A','B'),1), ('in','A',1)]
        self.assertEqual(balances(events), dict(A=1))
        self.assertEqual(rejected(iter(events)), [0])

    def test_moved_stock_is_available_to_later_debits(self):
        events = [('in','A',1), ('move',('A','B'),1), ('out','A',1),
                  ('move',('B','C'),1), ('out','B',1), ('out','C',1)]
        self.assertEqual(rejected(events), [2, 4])
        self.assertEqual(balances(events), {})
