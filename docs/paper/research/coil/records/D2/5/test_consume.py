import copy
import unittest

import coil


class StockTests(unittest.TestCase):
    def test_duplicate_receipt(self):
        receipts = [["e", "R", 2], ["e", "R", 2]]
        self.assertEqual(coil.consume({"R": 5}, receipts), {"R": 3})

    def test_first_id_wins_across_all_rolls(self):
        stock = {"A": 2, "B": 5, "C": 99}
        receipts = [
            ["x", "A", 2], ["y", "B", 1], ["x", "B", 3],
            ["z", "A", 2], ["y", "B", 6],
        ]
        original = copy.deepcopy(receipts)
        expected = {"A": -2, "B": 4, "C": 99}
        self.assertEqual(coil.consume(stock, receipts), expected)
        self.assertEqual(coil.consume(stock, receipts), expected)
        self.assertEqual(stock, {"A": 2, "B": 5, "C": 99})
        self.assertEqual(receipts, original)

    def test_empty_receipts(self):
        stock = {"A": 0}
        balances = coil.consume(stock, [])
        self.assertEqual(balances, stock)
        self.assertIsNot(balances, stock)
