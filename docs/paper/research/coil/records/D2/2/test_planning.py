import copy
import unittest
import coil


class Planning(unittest.TestCase):
    def test_queries(self):
        cases = [
            ("clean", [8, [[2, 5]]], [[0, 2], [5, 8]]),
            ("seam", [10, [], 3, 6], [4]),
            ("bins", [8, [4, 4, 3], 1], [[0], [1, 2]]),
            ("shade", [[["X", "Y", 2], ["Y", "Z", 2], ["Z", "X", 3]], "X", "Z"],
             ["X", "Y", "Z"]),
            ("folds", [[1, 2, 3, 4, 5], [2]], [5, 5, 5]),
            ("trolley", [["S0", "0E"]], [0, "DR"]),
            ("panel", [["..#", "..."]], [0, 0, 2, 2]),
            ("plaid", [10, [[3, 5]], 2, 2, 1], [1, 5, 7]),
            ("splice", [8, 1, [[5, 3], [4, 2], [8, 8]]], [0, 1]),
            ("blades", [0, [1, 0], [[0, 1], [2, 0]]], [1, [1, 0]]),
            ("shares", [3, [2, 2]], [1, 2]),
            ("loom", [[[2, 3, 2], [0, 2, 3]]], [1, 0]),
            ("finish", [[1, 2], [[1, 0]]], [3, 2]),
            ("twins", [[[1, 2], [1, 1]], [[1, 1], [1, 2]]], [1, 0]),
            ("bath", [2, 0, [[1, 2, 3], [2, 2, 3]]], [1]),
            ("portions", [3, [2, 2]], [2, 1]),
            ("depot", [[[-1, 1], [2, 1]]], [-1, 2, 3]),
            ("shrink", [3, [[2, 3, 2]]], 8),
            ("repairs", [[1, 3], [[1, 3, 1]]], None),
            ("carousel", [4, [[3, 2, 4]]], [4, 3, 2]),
            ("queue", [0, [[2, 4], [1, 1]]], [1, 0]),
            ("reconcile", [["a", "b"], ["b", "a"]], [[0, 1]]),
            ("recipe", [[["x", 2]], {"x": [["y", 3]]}], {"y": 6}),
            ("stencil", [[".#"], ["#", "."]], [0, 90, 0, 0]),
            ("dryer", [[[2, 3]]], [5, 5, [0]]),
            ("rush", [[[1, 2, 2, 3]]], [3, 3, [0]]),
            ("roster", [[2, 2], [[0, 1], [0, 1]]], [0, 1]),
            ("mixer", [[2, 1], [[2, 1, 3, 2]]], [1]),
            ("pipes", [[1, 1], [[0, 1, 4], [1, 0, 2]]], [1]),
            ("bundles", [[2, 2, 2], 2], [1]),
            ("stockroom", [1, ["a", "b", "b"]], [2, ["a"]]),
            ("crane", [["A", "", ""], ["", "", "A"]], [[0, 2]]),
        ]
        for name, data, expected in cases:
            with self.subTest(name=name):
                before = copy.deepcopy(data)
                self.assertEqual(coil.query(name, data), expected)
                self.assertEqual(data, before)
