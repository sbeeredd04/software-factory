import unittest

import coil


class CurrentIntake(unittest.TestCase):
    def test_linen_route(self):
        for width, route in ((81, "bench"), (95, "bench"), (100, "bench"), (101, "cart")):
            with self.subTest(width=width):
                self.assertEqual(coil.card("linen", width, 2)["route"], route)
                self.assertEqual(coil.slip("linen", width, 2),
                                 [f"LINEN-{width}", route, "remnant"])

    def test_pending_cotton_grade(self):
        for marks, grade in ((1, "sale"), (2, None), (3, None), (4, "remnant")):
            with self.subTest(marks=marks):
                self.assertEqual(coil.card("cotton", 80, marks), {
                    "route": "bench", "grade": grade, "tag": "COTTON-80",
                    "pending": ["grade"] if grade is None else [],
                })
                self.assertEqual(coil.slip("cotton", 81, marks),
                                 ["COTTON-81", "cart", grade])

    def test_manifest(self):
        rows = [["linen", 95, 0], ["cotton", 81, 2], ["silk", 60, 2], ["linen", 95, 0]]
        linen = {"route": "bench", "grade": "sale", "tag": "LINEN-95", "pending": []}
        cards = coil.manifest(rows)
        self.assertEqual(cards, [
            linen,
            {"route": "cart", "grade": None, "tag": "COTTON-81", "pending": ["grade"]},
            {"route": "cart", "grade": "remnant", "tag": "SILK-60", "pending": []},
            linen,
        ])
        self.assertIsNot(cards[0], cards[-1])
        self.assertEqual(coil.batches(rows), {"bench": 2, "cart": 2})
        self.assertEqual(coil.manifest([]), [])
