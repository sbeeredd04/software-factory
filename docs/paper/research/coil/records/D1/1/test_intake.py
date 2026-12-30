import unittest
import coil


class Intake(unittest.TestCase):
    def test_eighty(self):
        self.assertEqual(coil.card("cotton", 80, 1), dict(
            tag="COTTON-80", route=None, grade="sale", pending=["route"]))

    def test_silk(self):
        self.assertEqual(coil.slip("silk", 33, 2), ["SILK-33", "cart", "remnant"])
        self.assertEqual(coil.batches([["silk", 33, 2]]), {"cart": 1, "bench": 0})
