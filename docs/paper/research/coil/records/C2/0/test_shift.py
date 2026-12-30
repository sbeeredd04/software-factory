import unittest
import coil


class Shift(unittest.TestCase):
    def test_intake(self):
        self.assertEqual(coil.slip("silk", 20, 1), ["SILK-20", "cart", "sale"])
        self.assertEqual(coil.batches([["silk", 80, 0]]), {"cart": 1, "bench": 0})
        self.assertEqual(coil.card("cotton", 40, 1),
                         dict(route="bench", grade="sale", tag="COTTON-40", pending=[]))

    def test_boundary(self):
        self.assertEqual(coil.slip("cotton", 80, 2), ["COTTON-80", "bench", "remnant"])
        self.assertEqual(coil.batches([["linen", 80, 0], ["cotton", 81, 1]]),
                         {"bench": 1, "cart": 1})

    def test_planning(self):
        self.assertEqual(coil.query("clean", [8, [[2, 5]]]), [[0, 2], [5, 8]])
        self.assertEqual(coil.query("seam", [10, [], 3, 6]), [4])
        self.assertEqual(coil.query("bins", [8, [4, 4, 3], 1]), [[0], [1, 2]])
        self.assertEqual(coil.query("folds", [[1, 2, 3, 4, 5], [2]]), [5, 5, 5])
        self.assertEqual(coil.query("trolley", [["S0", "0E"]]), [0, "DR"])
        edges = [["X", "Y", 2], ["Y", "Z", 2], ["Z", "X", 3]]
        self.assertEqual(coil.query("shade", [edges, "X", "Z"]), ["X", "Y", "Z"])
