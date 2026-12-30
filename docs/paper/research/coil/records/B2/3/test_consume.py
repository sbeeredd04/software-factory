import unittest
from copy import deepcopy

import coil


class Stock(unittest.TestCase):
    def test_duplicate_receipt(self):
        receipts = [["e", "R", 2], ["e", "R", 2]]
        self.assertEqual(coil.consume({"R": 5}, receipts), {"R": 3})

    def test_first_id_wins_across_rolls(self):
        stock = {"A": 3, "B": 4, "C": 9}
        receipts = [
            ["x", "B", 2], ["y", "A", 5], ["x", "A", 8],
            ["z", "B", 2], ["y", "A", 9],
        ]
        original = deepcopy(receipts)
        for _ in range(2):
            self.assertEqual(coil.consume(stock, receipts), {"A": -2, "B": 0, "C": 9})
        self.assertEqual(stock, {"A": 3, "B": 4, "C": 9})
        self.assertEqual(receipts, original)

    def test_no_receipts(self):
        stock = {"A": 4}
        result = coil.consume(stock, [])
        self.assertEqual(result, stock)
        self.assertIsNot(result, stock)
