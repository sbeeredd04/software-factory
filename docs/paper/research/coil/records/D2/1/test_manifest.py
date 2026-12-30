import unittest

import coil


class ManifestTests(unittest.TestCase):
    def test_linen_route(self):
        linen = ("linen", 95, 2)
        self.assertEqual(coil.card(*linen), {
            "route": "bench", "grade": "remnant", "tag": "LINEN-95", "pending": []
        })
        self.assertEqual(coil.slip(*linen), ["LINEN-95", "bench", "remnant"])
        self.assertEqual(coil.batches([linen, ("linen", 100, 0), ("linen", 101, 1)]),
                         {"bench": 2, "cart": 1})

    def test_cotton_grade_dispute(self):
        for marks, grade in [(1, "sale"), (2, None), (3, None), (4, "remnant")]:
            with self.subTest(marks=marks):
                row = ("cotton", 81, marks)
                self.assertEqual(coil.card(*row), {
                    "tag": "COTTON-81", "route": "cart", "grade": grade,
                    "pending": ["grade"] if grade is None else [],
                })
                self.assertEqual(coil.slip(*row), ["COTTON-81", "cart", grade])
                self.assertEqual(coil.batches([row]), {"bench": 0, "cart": 1})

    def test_manifest_order_and_duplicates(self):
        rows = [["cotton", 80, 2], ["linen", 95, 1], ["cotton", 80, 2]]
        cotton = dict(tag="COTTON-80", route="bench", grade=None, pending=["grade"])
        linen = dict(tag="LINEN-95", route="bench", grade="sale", pending=[])
        cards = coil.manifest(rows)
        self.assertEqual(cards, [cotton, linen, cotton])
        self.assertIsNot(cards[0], cards[2])
        self.assertEqual(coil.manifest([]), [])
