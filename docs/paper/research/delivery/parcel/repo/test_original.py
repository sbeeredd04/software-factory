from unittest import TestCase

from parcels import counts, held_mass


class Intake(TestCase):
    def test_intake(self):
        rows = [("x", "A", 3, False), ("x", "C", 4, True), ("y", "A", 8, False)]
        self.assertEqual(counts(rows), (2, 0, 0))
        self.assertEqual(held_mass(rows), 4)
        self.assertEqual(counts([]), (0, 0, 0))
