import unittest
import coil


class Intake(unittest.TestCase):
    def test_linen(self):
        self.assertEqual(coil.card("linen", 95, 2),
                         dict(route="bench", grade="remnant", tag="LINEN-95", pending=[]))
        self.assertEqual(coil.slip("linen", 95, 1), ["LINEN-95", "bench", "sale"])
        self.assertEqual(coil.batches([["linen", width, 1] for width in (95, 100, 101)]),
                         {"bench": 2, "cart": 1})

    def test_cotton(self):
        for marks in (2, 3):
            self.assertEqual(coil.card("cotton", 95, marks),
                             dict(route="cart", grade=None, tag="COTTON-95", pending=["grade"]))
            self.assertEqual(coil.slip("cotton", 80, marks), ["COTTON-80", "bench", None])
        self.assertEqual(coil.card("cotton", 81, 4)["grade"], "remnant")
        self.assertEqual(coil.batches([["cotton", 80, 2]]), {"bench": 1, "cart": 0})

    def test_manifest(self):
        rows = [["linen", 95, 2], ["cotton", 80, 2], ["linen", 95, 2]]
        cards = coil.manifest(rows)
        self.assertEqual(cards, [coil.card(*row) for row in rows])
        self.assertIsNot(cards[0], cards[2])
        self.assertEqual(coil.manifest([]), [])

    def test_duplicate_receipt(self):
        stock = {"R": 5, "S": 3}
        rows = [["e", "R", 2], ["e", "R", 2]]
        self.assertEqual(coil.consume(stock, rows), {"R": 3, "S": 3})
        rows.extend([["f", "R", 4], ["e", "S", 7]])
        self.assertEqual(coil.consume(stock, rows), {"R": -1, "S": 3})
        self.assertEqual(stock, {"R": 5, "S": 3})
