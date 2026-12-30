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

    def test_exact_withdrawal_removes_sku(self):
        self.assertEqual(balances([('in','A',2), ('out','A',2)]), {})

    def test_overdraw_rejected_whole_and_processing_continues(self):
        events = [('in','A',2), ('out','A',3), ('out','A',1)]
        self.assertEqual(balances(events), {'A':1})

    def test_no_borrowing_from_later_receipt(self):
        events = [('out','A',1), ('in','A',4)]
        self.assertEqual(balances(events), {'A':4})

    def test_skus_are_separate_and_case_sensitive(self):
        events = [('in','A',2), ('out','a',1), ('out','B',1)]
        self.assertEqual(balances(events), {'A':2})

    def test_rejected_positions_are_zero_based_in_input_order(self):
        events = [('out','B',1), ('in','A',2), ('adjust','A',9),
                  ('out','A',3), ('out','A',2), ('out','A',1)]
        self.assertEqual(rejected(events), [0, 3, 5])
        self.assertEqual(balances(events), {})

    def test_nothing_rejected(self):
        self.assertEqual(rejected([]), [])
        self.assertEqual(rejected([('in','A',1), ('out','A',1), ('adjust','A',5)]), [])

    def test_input_not_mutated(self):
        events = [('in','A',1), ('out','A',2)]
        balances(events)
        rejected(events)
        self.assertEqual(events, [('in','A',1), ('out','A',2)])

    def test_move_transfers_to_new_and_existing_sku(self):
        events = [('in','A',5), ('move',('A','B'),2)]
        self.assertEqual(balances(events), {'A':3, 'B':2})
        events.append(('move',('A','B'),1))
        self.assertEqual(balances(events), {'A':2, 'B':3})
        self.assertEqual(rejected(events), [])

    def test_exact_move_removes_source(self):
        events = [('in','A',2), ('move',('A','a'),2)]
        self.assertEqual(balances(events), {'a':2})

    def test_overdrawn_move_changes_neither_sku_and_is_reported(self):
        events = [('in','A',2), ('in','B',1), ('move',('A','B'),3), ('out','A',2)]
        self.assertEqual(balances(events), {'B':1})
        self.assertEqual(rejected(events), [2])

    def test_move_cannot_borrow_from_later_receipt(self):
        events = [('move',('A','B'),1), ('in','A',1)]
        self.assertEqual(balances(events), {'A':1})
        self.assertEqual(rejected(events), [0])

    def test_moves_and_withdrawals_apply_in_order(self):
        events = [('out','B',1), ('in','A',2), ('move',('A','B'),2),
                  ('out','A',1), ('out','B',1), ('move',('B','A'),2),
                  ('move',('B','A'),1)]
        self.assertEqual(balances(events), {'A':1})
        self.assertEqual(rejected(events), [0, 3, 5])

    def test_move_input_not_mutated(self):
        events = [('in','A',1), ('move',['A','B'],1), ('move',['A','B'],1)]
        balances(events)
        rejected(events)
        self.assertEqual(events, [('in','A',1), ('move',['A','B'],1), ('move',['A','B'],1)])
