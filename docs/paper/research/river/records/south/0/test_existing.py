import unittest

import common
import north
import south


class Reports(unittest.TestCase):
    def test_readings(self):
        rows = [("b", 3, 8), ("b", 2, 6), ("a", 4, 12), ("c", 0, 13)]
        self.assertEqual(common.snapshot(rows), {"a": 12, "b": 8, "c": 13})
        self.assertEqual(north.profile(rows), [12, 8, 13])
        self.assertEqual(south.changes(rows), [-4, 5])

    def test_sealed(self):
        rows = [("a", 1, 9), ("b", 1, 5), ("a", 1, 2)]
        self.assertEqual(common.snapshot(rows, sealed=True), {"a": 9, "b": 5})
        self.assertEqual(north.profile(rows, sealed=True), [9, 5])
        self.assertEqual(south.changes(rows, sealed=True), [-4])


if __name__ == "__main__":
    unittest.main()
