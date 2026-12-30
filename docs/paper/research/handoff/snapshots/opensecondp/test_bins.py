import unittest
from bins import balances, rejected


class TestBins(unittest.TestCase):
    def test_receipts_and_unknown(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        self.assertEqual(balances(events), {'A':3, 'a':9})

    def test_empty(self):
        self.assertEqual(balances([]), {})


class TestWithdrawals(unittest.TestCase):
    def test_partial_withdrawal(self):
        self.assertEqual(balances([('in','A',5), ('out','A',2)]), {'A':3})

    def test_zero_is_absent(self):
        self.assertEqual(balances([('in','A',2), ('out','A',2)]), {})

    def test_overdraw_rejected_whole_and_processing_continues(self):
        events = [('in','A',2), ('out','A',3), ('out','A',1), ('in','A',4)]
        self.assertEqual(balances(events), {'A':5})

    def test_no_borrowing_from_later_receipt(self):
        self.assertEqual(balances([('out','A',1), ('in','A',1)]), {'A':1})

    def test_sku_case_is_distinct(self):
        self.assertEqual(balances([('in','a',1), ('out','A',1)]), {'a':1})

    def test_rejected_positions_in_input_order(self):
        events = [('out','B',1), ('adjust','A',9), ('in','A',2), ('out','A',3),
                  ('out','A',2), ('out','A',1)]
        self.assertEqual(rejected(events), [0, 3, 5])

    def test_nothing_rejected(self):
        self.assertEqual(rejected([]), [])
        self.assertEqual(rejected([('in','A',1), ('out','A',1), ('adjust','A',5)]), [])

    def test_input_not_mutated(self):
        events = [('in','A',1), ('out','A',2)]
        balances(events)
        self.assertEqual(events, [('in','A',1), ('out','A',2)])


class TestTransfers(unittest.TestCase):
    def test_partial_move(self):
        events = [('in','A',5), ('in','B',1), ('move',('A','B'),2)]
        self.assertEqual(balances(events), {'A':3, 'B':3})
        self.assertEqual(rejected(events), [])

    def test_move_all_removes_source_and_creates_usable_target(self):
        events = [('in','A',2), ('move',('A','B'),2)]
        self.assertEqual(balances(events), {'B':2})
        self.assertEqual(balances(events + [('out','B',2)]), {})

    def test_overdraw_changes_neither_side_and_is_reported(self):
        events = [('in','A',2), ('move',('A','B'),3), ('out','B',1),
                  ('move',('A','B'),1), ('in','A',5)]
        self.assertEqual(balances(events), {'A':6, 'B':1})
        self.assertEqual(rejected(events), [1, 2])

    def test_move_from_absent_sku_adds_no_entries(self):
        events = [('move',('A','B'),1), ('in','A',1)]
        self.assertEqual(balances(events), {'A':1})
        self.assertEqual(rejected(events), [0])
