import unittest
from bins import balances, rejected


class TestBins(unittest.TestCase):
    def test_receipts_and_unknown(self):
        events = [('in','A',2), ('in','A',1), ('adjust','A',7), ('in','a',9)]
        self.assertEqual(balances(events), {'A':3, 'a':9})

    def test_empty(self):
        self.assertEqual(balances([]), {})

    def test_withdrawals(self):
        events = [('in','A',5), ('out','A',2), ('in','B',1), ('out','B',1)]
        self.assertEqual(balances(events), {'A':3})

    def test_overdraw_is_rejected_whole_and_processing_continues(self):
        events = [('out','A',1), ('in','A',2), ('out','A',3), ('out','a',1),
                  ('out','A',1)]
        self.assertEqual(balances(events), {'A':1})

    def test_rejected_positions_in_input_order(self):
        events = [('out','A',1), ('in','A',2), ('adjust','A',9), ('out','A',3),
                  ('out','A',2), ('out','A',1)]
        self.assertEqual(rejected(events), [0, 3, 5])
        self.assertEqual(balances(events), {})

    def test_nothing_rejected(self):
        self.assertEqual(rejected([]), [])
        self.assertEqual(rejected([('in','A',1), ('out','A',1), ('x','A',5)]), [])

    def test_input_is_not_mutated(self):
        events = [('in','A',1), ('out','A',2)]
        balances(events)
        self.assertEqual(events, [('in','A',1), ('out','A',2)])

    def test_move_transfers_stock(self):
        events = [('in','A',5), ('in','B',1), ('move',('A','B'),2)]
        self.assertEqual(balances(events), {'A':3, 'B':3})
        self.assertEqual(rejected(events), [])

    def test_move_of_all_stock_drops_source(self):
        events = [('in','A',2), ('move',('A','a'),2), ('out','a',2)]
        self.assertEqual(balances(events), {})
        self.assertEqual(rejected(events), [])

    def test_overdrawing_move_is_rejected_whole(self):
        events = [('move',('A','B'),1), ('in','A',2), ('move',('A','B'),3),
                  ('out','B',1), ('move',('A','C'),1), ('in','A',5)]
        self.assertEqual(balances(events), {'A':6, 'C':1})
        self.assertEqual(rejected(events), [0, 2, 3])

    def test_move_does_not_mutate_input(self):
        events = [('in','A',1), ('move',('A','B'),1)]
        balances(events)
        rejected(events)
        self.assertEqual(events, [('in','A',1), ('move',('A','B'),1)])
