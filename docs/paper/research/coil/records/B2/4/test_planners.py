import unittest
from copy import deepcopy

import coil


class Planners(unittest.TestCase):
    def test_catalogue(self):
        cases = [
            ("clean", [8, [[2, 5]]], [[0, 2], [5, 8]]),
            ("panel", [["..", ".#"]], [0, 0, 1, 2]),
            ("plaid", [10, [[4, 5]], 2, 2, 1], [1, 5, 7]),
            ("seam", [10, [], 3, 6], [4]),
            ("bins", [8, [4, 4, 3], 1], [[0], [1, 2]]),
            ("splice", [5, 1, [[3, 1], [3, 2], [5, 4]]], [0, 1]),
            ("blades", [0, [1, 0], [[0, 2], [1, 0]]], [2, [1, 0]]),
            ("shares", [2, [2, 3]], [1, 1]),
            ("loom", [[[0, 2, 5], [0, 1, 3], [1, 2, 2]]], [0]),
            ("shade", [[["X", "Y", 2], ["Y", "Z", 2], ["Z", "X", 3]], "X", "Z"],
             ["X", "Y", "Z"]),
            ("finish", [[3, 4], [[1, 0]]], [7, 4]),
            ("twins", [[[1, 2], [2, 3]], [[2, 3], [1, 2]]], [1, 0]),
            ("bath", [8, 0, [[5, 1, 1], [3, 2, 1]]], [0]),
            ("portions", [5, [1, 1]], [3, 2]),
            ("depot", [[[-1, 1], [4, 1]]], [-1, 4, 5]),
            ("shrink", [2, [[2, 3, 1]]], 5),
            ("repairs", [[3], [[2, 3, 1], [3, 4, 2]]], [1]),
            ("carousel", [5, [[4, 2, 2]]], [2, 4, 2]),
            ("queue", [2, [[0, 4], [3, 2]]], [1, 0]),
            ("reconcile", [["a", "b"], ["b", "a"]], [[0, 1]]),
            ("recipe", [[["x", 2]], {"x": [["y", 3]]}], {"y": 6}),
            ("trolley", [["S0", "0E"]], [0, "DR"]),
            ("folds", [[1, 2, 3, 4, 5], [2]], [5, 5, 5]),
            ("stencil", [[".."], [".", "."]], [0, 90, 0, 0]),
            ("dryer", [[[2, 3]]], [5, 5, [0]]),
            ("rush", [[[1, 3, 2, 5]]], [10, 4, [0]]),
            ("roster", [[2, 1], [[0, 1], [0]]], [1, 0]),
            ("mixer", [[4, 6], [[2, 3, 1, 2]]], [2]),
            ("pipes", [[1, 1], [[0, 1, 8], [1, 0, 7]]], [1]),
            ("bundles", [[3, 2, 3], 2], [1]),
            ("stockroom", [2, ["B", "A", "C"]], [3, ["A"]]),
            ("crane", [["A", "", ""], ["", "", "A"]], [[0, 2]]),
        ]
        for name, data, expected in cases:
            with self.subTest(name=name):
                original = deepcopy(data)
                self.assertEqual(coil.query(name, data), expected)
                self.assertEqual(data, original)

    def test_infeasible_plans(self):
        cases = [
            ("seam", [5, [[2, 4]], 2, 3]),
            ("bins", [2, [3], 0]),
            ("finish", [[1, 1], [[0, 1], [1, 0]]]),
            ("recipe", [[["a", 1]], {"a": [["a", 1]]}]),
            ("roster", [[2], [[0], [0]]]),
            ("mixer", [[2, 1], [[1, 1, 1, 2]]]),
            ("trolley", [["S#E"]]),
            ("crane", [["A", "", ""], ["B", "", ""]]),
        ]
        for name, data in cases:
            with self.subTest(name=name):
                self.assertIsNone(coil.query(name, data))
