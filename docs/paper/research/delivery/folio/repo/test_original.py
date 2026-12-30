import unittest

from folio import dues, journal


class Legacy(unittest.TestCase):
    def test_offsets(self):
        rows = [("C", "a", 3), ("D", "b", 0), ("C", "b", -3)]
        self.assertEqual(dues(rows), {"C": 0, "D": 0})
        self.assertEqual(journal(rows), [("a", 3), ("b", 0), ("b", -3)])

    def test_empty(self):
        self.assertEqual(dues([]), {})
        self.assertEqual(journal([]), [])
