import unittest

import north


class North(unittest.TestCase):
    def test_hits_and_plateaus(self):
        xs = [0, 3, 3, 0, 4, 0, 0, 3]
        self.assertEqual(north.bursts(xs, 3, 1), [(1, 4), (7, 7)])
        self.assertEqual(north.crests(xs), [1, 4])
        self.assertEqual(north.calm(xs, 0), (1, 2))
        self.assertEqual(north.calm([], 2), None)

    def test_sums(self):
        self.assertEqual(north.rise([-1, 3, 2, -3, 2, 3], 5), (1, 2))
        self.assertIsNone(north.rise([3, -4, 1], 4))
        self.assertEqual(north.pivots([0, 0]), [0, 1])
        self.assertEqual(north.beacons([-2, 9, -5], 2), -7)
        self.assertEqual(north.beacons([4, 7, 2, 6], 2), 13)
        self.assertIsNone(north.beacons([1, 2], 2))
        self.assertEqual(north.beacons([], 0), 0)

    def test_windows(self):
        xs = [3, -2, 8, 1]
        self.assertEqual(north.smooth(xs, 2), [-2, -2, 1])
        self.assertEqual(north.smooth(xs, 5), [])
        self.assertEqual(xs, [3, -2, 8, 1])
