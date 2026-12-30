import unittest
from copy import deepcopy

import stock
from test_stock import hold, lot


class ShiftTests(unittest.TestCase):
    def setUp(self):
        self.lots = [
            lot("Z", "pea", 11, 2, [hold(3, 8), hold(4, 6)]),
            lot("B", "pea", 8, 9),
            lot("A", "bean", 2, 7, [hold(5, 9)]),
            lot("C", "mint", 10, 1),
        ]
        self.original = deepcopy(self.lots)

    def tearDown(self):
        self.assertEqual(self.lots, self.original)

    def test_picks_rank_positive_counts_and_break_ties_before_limiting(self):
        self.assertEqual(stock.picks(self.lots, 6, 2), [("C", 10), ("B", 8)])
        self.assertEqual(stock.picks(self.lots, 6, 9), [("C", 10), ("B", 8), ("Z", 8)])
        self.assertEqual(stock.picks(self.lots, 5, 3), [("C", 10), ("B", 8), ("Z", 4)])

    def test_empty_picks(self):
        self.assertEqual(stock.picks(self.lots, 6, 0), [])
        self.assertEqual(stock.picks(self.lots, 6, -1), [])
        self.assertEqual(stock.picks([], 6, 5), [])

    def test_positive_shortages_only(self):
        targets = {"pea": 16, "mint": 3, "bean": 7, "rice": 3, "oat": 0}
        original = targets.copy()
        self.assertEqual(stock.restocks(self.lots, 6, targets), {"bean": 7, "rice": 3})
        self.assertEqual(stock.restocks(self.lots, 5, {"pea": 16}), {"pea": 4})
        self.assertEqual(stock.restocks([], 6, {"rice": 3}), {"rice": 3})
        self.assertEqual(stock.restocks(self.lots, 6, {}), {})
        self.assertEqual(targets, original)

    def test_sheet_lists_all_sorted_lots_and_both_counts(self):
        self.assertEqual(
            stock.sheet(self.lots, 6),
            "id,crop,free,sealed\n"
            "A,bean,0,7\n"
            "B,pea,8,9\n"
            "C,mint,10,1\n"
            "Z,pea,8,2\n",
        )
        self.assertEqual(stock.sheet([], 6), "id,crop,free,sealed\n")

    def test_sheet_quotes_special_characters(self):
        cards = [lot("P,1", 'red "sweet"\npea', 3, 0)]
        self.assertEqual(
            stock.sheet(cards, 5),
            'id,crop,free,sealed\n"P,1","red ""sweet""\npea",3,0\n',
        )
