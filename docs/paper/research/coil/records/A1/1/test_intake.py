import unittest
import coil


class Intake(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(coil.card("cotton", 80, 2), {
            "route": None, "grade": "remnant", "tag": "COTTON-80",
            "pending": ["route"],
        })
        self.assertEqual(coil.slip("linen", 80, 1), ["LINEN-80", None, "sale"])

    def test_silk(self):
        self.assertEqual(coil.card("silk", 20, 0), {
            "route": "cart", "grade": "sale", "tag": "SILK-20", "pending": [],
        })
        self.assertEqual(coil.slip("silk", 80, 2), ["SILK-80", "cart", "remnant"])

    def test_batches(self):
        self.assertEqual(coil.batches([]), {"bench": 0, "cart": 0})
        rows = [["cotton", 79, 0], ["linen", 80, 2], ["cotton", 81, 1], ["silk", 9, 3]]
        self.assertEqual(coil.batches(rows), {"bench": 1, "cart": 2})
