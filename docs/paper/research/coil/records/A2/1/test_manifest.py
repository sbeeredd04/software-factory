import unittest

import coil


class Manifest(unittest.TestCase):
    def test_linen_route(self):
        row = ["linen", 95, 2]
        self.assertEqual(coil.card(*row)["route"], "bench")
        self.assertEqual(coil.slip(*row), ["LINEN-95", "bench", "remnant"])
        rows = [row, ["linen", 100, 0], ["linen", 101, 0]]
        self.assertEqual(coil.batches(rows), {"bench": 2, "cart": 1})

    def test_complete_cards_including_repeats(self):
        linen = {"tag": "LINEN-95", "route": "bench", "grade": "sale", "pending": []}
        silk = {"tag": "SILK-20", "route": "cart", "grade": "remnant", "pending": []}
        rows = [["linen", 95, 1], ["silk", 20, 2], ["linen", 95, 1]]
        self.assertEqual(coil.manifest(rows), [linen, silk, linen])
        self.assertEqual(coil.manifest([]), [])
