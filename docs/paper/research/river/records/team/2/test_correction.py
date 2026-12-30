import unittest
import common
import north
import south


class Correction(unittest.TestCase):
    def test_latest_reading(self):
        rows = [('b', 3, 9), ('a', 2, 5), ('b', 3, 4), ('b', 1, 0)]
        self.assertEqual(south.changes(rows), [-1])
        self.assertEqual(north.profile(rows), [5, 4])
        self.assertEqual(common.snapshot(rows), {'a': 5, 'b': 4})
        self.assertEqual(south.changes(rows, sealed=True), [4])
        self.assertEqual(north.profile(rows, sealed=True), [5, 9])
        self.assertEqual(common.snapshot(rows, sealed=True), {'a': 5, 'b': 9})
