import unittest

import coil


class Intake(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(coil.card("cotton", 80, 2), {
            "route": None, "grade": "remnant", "tag": "COTTON-80",
            "pending": ["route"],
        })

    def test_narrow_silk(self):
        self.assertEqual(coil.slip("silk", 20, 1), ["SILK-20", "cart", "sale"])

    def test_batches(self):
        self.assertEqual(coil.batches([]), {"bench": 0, "cart": 0})
        self.assertEqual(coil.batches([
            ["cotton", 79, 0], ["linen", 81, 1], ["cotton", 80, 2],
        ]), {"bench": 1, "cart": 1})
