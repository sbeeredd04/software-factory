import unittest
from copy import deepcopy

import stock
from test_stock import hold, lot


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.cards = [
            lot("C", "pea", 9, 0, [hold(5, 7), hold(2, 6)]),
            lot("A", "pea", 4, 2),
            lot("B", "bean", 2, 4, [hold(3, 8)]),
            lot("D", "corn", 7, 0),
        ]
        self.original = deepcopy(self.cards)

    def tearDown(self):
        self.assertEqual(self.cards, self.original)

    def test_picks_rank_by_free_then_id_and_omit_empty_lots(self):
        self.assertEqual(stock.picks(self.cards, 6, 10), [("D", 7), ("A", 4), ("C", 4)])
        self.assertEqual(stock.picks(self.cards, 6, 2), [("D", 7), ("A", 4)])
        self.assertEqual(stock.picks(self.cards, 6, 0), [])
        self.assertEqual(stock.picks(self.cards, 6, -1), [])
        self.assertEqual(stock.picks([], 6, 1), [])

    def test_restocks_count_each_crop_and_include_absent_crops(self):
        targets = {"pea": 11, "bean": 2, "corn": 7, "mint": 5, "kale": 0}
        original = targets.copy()
        self.assertEqual(
            stock.restocks(self.cards, 6, targets),
            {"pea": 3, "bean": 2, "mint": 5},
        )
        self.assertEqual(targets, original)
        self.assertEqual(stock.restocks(self.cards, 6, {"pea": 7}), {})
        self.assertEqual(stock.restocks([], 6, {"corn": 3}), {"corn": 3})
