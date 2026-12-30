import unittest

import coil


class Stock(unittest.TestCase):
    def test_duplicate_receipt(self):
        self.assertEqual(coil.consume({"R": 5}, [["e", "R", 2], ["e", "R", 2]]), {"R": 3})

    def test_first_row_wins_across_codes(self):
        stock = {"R": 5, "B": 7, "G": 1}
        rows = [["x", "R", 2], ["y", "B", 3], ["x", "B", 4], ["z", "R", 6]]
        expected = {"R": -3, "B": 4, "G": 1}
        self.assertEqual(coil.consume(stock, rows), expected)
        self.assertEqual(coil.consume(stock, rows), expected)
        self.assertEqual(stock, {"R": 5, "B": 7, "G": 1})
