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

    def test_only_disputed_cotton_grades_are_pending(self):
        expected = {"route": "bench", "grade": None, "tag": "COTTON-80", "pending": ["grade"]}
        self.assertEqual(coil.card("cotton", 80, 2), expected)
        self.assertEqual(coil.manifest([["cotton", 80, 2]]), [expected])
        self.assertEqual(coil.slip("cotton", 81, 3), ["COTTON-81", "cart", None])
        self.assertEqual(coil.batches([["cotton", 80, 2], ["cotton", 81, 3]]),
                         {"bench": 1, "cart": 1})
        for marks, grade in [(1, "sale"), (4, "remnant")]:
            card = coil.card("cotton", 79, marks)
            self.assertEqual(card["grade"], grade)
            self.assertEqual(card["pending"], [])

    def test_disputed_grades_keep_their_tags_and_routes(self):
        rows = [["cotton", 95, 2], ["cotton", 80, 3]]
        self.assertEqual(coil.manifest(rows), [
            {"tag": "COTTON-95", "route": "cart", "grade": None, "pending": ["grade"]},
            {"tag": "COTTON-80", "route": "bench", "grade": None, "pending": ["grade"]},
        ])
