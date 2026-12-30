import unittest
import shop


class Stock(unittest.TestCase):
    def test_preserve(self):
        rows = [("a", -2), ("b", 6), ("b", -1), ("a", 5)]
        self.assertEqual(shop.orders(rows), {"b": (5, 2), "a": (5, 4)})
        self.assertEqual(shop.ready(rows, 5), ["a", "b"])
