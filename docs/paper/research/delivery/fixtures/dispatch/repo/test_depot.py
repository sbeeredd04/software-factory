import unittest

from app import Depot


class Loading(unittest.TestCase):
    def test_full(self):
        depot = Depot({"v": 8}, {"v": 2})
        self.assertEqual(depot.load("a", "v", 8), 16)
        self.assertEqual(depot.manifest("v"), ["a"])
        self.assertRaises(ValueError, depot.load, "b", "v", 1)

    def test_cancel(self):
        depot = Depot({"v": 8}, {"v": 2})
        depot.load("a", "v", 3)
        self.assertTrue(depot.cancel("a"))
        self.assertFalse(depot.cancel("a"))
        self.assertEqual(depot.free("v"), 8)
