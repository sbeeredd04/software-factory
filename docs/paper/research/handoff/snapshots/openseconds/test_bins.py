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

    def test_zero_stock_is_absent_and_can_be_restocked(self):
        events = [('in','A',2), ('out','A',2)]
        self.assertEqual(balances(events), {})
        self.assertEqual(balances(events + [('in','A',1)]), {'A':1})

    def test_overdraw_is_rejected_whole_without_borrowing(self):
        events = [('out','A',1), ('in','A',2), ('out','A',3), ('out','a',1), ('out','A',1)]
        original = list(events)
        self.assertEqual(balances(events), {'A':1})
        self.assertEqual(events, original)

    def test_rejected_positions(self):
        events = [('out','A',1), ('in','A',2), ('adjust','A',9), ('out','A',3),
                  ('out','a',1), ('out','A',2), ('out','A',1)]
        original = list(events)
        self.assertEqual(rejected(events), [0, 3, 4, 6])
        self.assertEqual(balances(events), {})
        self.assertEqual(events, original)

    def test_nothing_rejected(self):
        self.assertEqual(rejected([]), [])
        self.assertEqual(rejected([('in','A',1), ('out','A',1), ('adjust','A',5)]), [])

    def test_one_shot_iterable(self):
        self.assertEqual(rejected(iter([('out','A',1)])), [0])

    def test_move(self):
        events = [('in','A',5), ('move',('A','B'),2)]
        original = list(events)
        self.assertEqual(balances(events), {'A':3, 'B':2})
        self.assertEqual(rejected(events), [])
        self.assertEqual(events, original)

    def test_move_of_all_stock_drops_source_and_target_is_usable(self):
        events = [('in','A',2), ('in','a',1), ('move',('A','a'),2), ('out','a',3)]
        self.assertEqual(balances(events), {})
        self.assertEqual(rejected(events), [])

    def test_overdrawn_move_is_rejected_whole_without_borrowing(self):
        events = [('move',('A','B'),1), ('in','A',2), ('in','B',1),
                  ('move',('A','B'),3), ('out','B',2), ('out','A',3)]
        self.assertEqual(balances(events), {'A':2, 'B':1})
        self.assertEqual(rejected(events), [0, 3, 4, 5])
