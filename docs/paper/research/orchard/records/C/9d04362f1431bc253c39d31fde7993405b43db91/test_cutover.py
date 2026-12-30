import unittest
from copy import deepcopy

import stock
from test_stock import hold, lot


class CutoverTests(unittest.TestCase):
    def test_live_counts_release_each_hold_on_its_expiry_day(self):
        card = lot("Q", "lavender", 11, 2, [hold(4, 6), hold(3, 8)])
        original = deepcopy(card)
        for day, expected in [(5, 4), (6, 8), (7, 8), (8, 11)]:
            with self.subTest(day=day):
                self.assertEqual(stock.free(card, day), expected)
                self.assertEqual(stock.by_crop([card], day), {"lavender": expected})
                self.assertEqual(stock.frozen([card]), {"Q": 2})
        self.assertEqual(card, original)
