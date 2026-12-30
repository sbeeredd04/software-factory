import unittest
from copy import deepcopy

import stock
from test_stock import hold, lot


class ExpiryTests(unittest.TestCase):
    def test_only_open_holds_before_expiry_reserve_packets(self):
        cards = [
            lot("Q", "lavender", 11, 2, [hold(4, 6), hold(3, 8)]),
            lot("A", "lavender", 5, 0, [
                hold(2, 9, "collected"), hold(1, 6), hold(2, 9, "released")
            ]),
        ]
        original = deepcopy(cards)
        for day, first, total in [(5, 4, 8), (6, 8, 13), (7, 8, 13), (8, 11, 16)]:
            with self.subTest(day=day):
                self.assertEqual(stock.free(cards[0], day), first)
                self.assertEqual(stock.by_crop(cards, day), {"lavender": total})
                self.assertEqual(stock.frozen(cards), {"Q": 2, "A": 0})
        self.assertEqual(cards, original)
