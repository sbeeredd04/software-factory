import unittest
from copy import deepcopy

import stock
from test_stock import hold, lot


class ExpiryTests(unittest.TestCase):
    def test_only_open_holds_with_a_later_expiry_reserve_packets(self):
        holds = [hold(3, 8), hold(4, 6), hold(1, 9, "released"), hold(2, 9, "collected")]
        card = lot("Q", "lavender", 11, 2, holds)
        original = deepcopy(card)
        for day, expected in [(5, 4), (6, 8), (7, 8), (8, 11)]:
            with self.subTest(day=day):
                self.assertEqual(stock.free(card, day), expected)
                self.assertEqual(stock.by_crop([card], day), {"lavender": expected})
                self.assertEqual(stock.frozen([card]), {"Q": 2})
                self.assertEqual(card, original)
