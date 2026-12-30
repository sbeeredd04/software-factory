import unittest
import coil


class Intake(unittest.TestCase):
    def test_eighty(self):
        self.assertEqual(coil.card("cotton", 80, 1), dict(
            tag="COTTON-80", route="bench", grade="sale", pending=[]))

    def test_silk(self):
        self.assertEqual(coil.slip("silk", 33, 2), ["SILK-33", "cart", "remnant"])
        self.assertEqual(coil.batches([["silk", 33, 2]]), {"cart": 1, "bench": 0})

    def test_threshold(self):
        self.assertEqual(coil.batches([["linen", 80, 2], ["cotton", 81, 0],
                                       ["silk", 80, 0]]), {"bench": 1, "cart": 2})
