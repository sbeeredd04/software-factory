from unittest import TestCase

from theater import waiting, population


class House(TestCase):
    def test_audience(self):
        rows = [("a", "A", 3, True), ("b", "C", 2, False), ("c", "A", 1, True)]
        self.assertEqual(waiting(rows), ("b",))
        self.assertEqual(population(rows), (2, 0, 1))
        self.assertEqual(population([]), (0, 0, 0))
