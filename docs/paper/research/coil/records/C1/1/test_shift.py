import unittest
import coil


class Shift(unittest.TestCase):
    def test_intake(self):
        self.assertEqual(coil.slip("silk", 20, 1), ["SILK-20", "cart", "sale"])
        self.assertEqual(coil.batches([["silk", 80, 0]]), {"cart": 1, "bench": 0})
        self.assertEqual(coil.card("cotton", 40, 1),
                         dict(route="bench", grade="sale", tag="COTTON-40", pending=[]))
