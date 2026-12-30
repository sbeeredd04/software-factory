import unittest
from copy import deepcopy

import coil


class PlannerEdges(unittest.TestCase):
    def check_cases(self, cases):
        for name, data, expected in cases:
            with self.subTest(name=name):
                original = deepcopy(data)
                self.assertEqual(coil.query(name, data), expected)
                self.assertEqual(data, original)
                self.assertEqual(coil.query(name, data), expected)

    def test_cutting(self):
        self.check_cases([
            ("clean", [12, [[9, 17], [-1, 2], [5, 7], [4, 6]]], [[2, 4], [7, 9]]),
            ("panel", [["..#.", "..#.", "###.", "###."]], [0, 0, 2, 2]),
            ("plaid", [20, [[4, 7]], 3, 2, 1], [1, 7, 11, 15]),
            ("seam", [12, [[4, 6]], 4, 6], [6]),
            ("bins", [8, [5, 5, 2, 2], 1], [[0, 2], [1, 3]]),
            ("splice", [7, 1, [[4, 1], [4, 1], [7, 2], [8, 2]]], [2]),
            ("shrink", [3, [[2, 3, 1], [1, 2, 1]]], 14),
            ("repairs", [[2, 3], [[0, 3, 1], [3, 4, 1], [2, 4, 2]]], [2]),
            ("folds", [[1, 2, 3, 4], [3, 1]], [9, 1]),
            ("stencil", [[".", "#"], [".#"]], [0, 90, 0, 0]),
            ("bundles", [[0, 0, 0, 0], 3], [1, 2]),
        ])

    def test_scheduling_and_routes(self):
        self.check_cases([
            ("blades", [0, [1, 0, 1], [[0, 3], [2, 0]]], [3, [1, 0, 2]]),
            ("loom", [[[2, 3, 2], [0, 2, 2], [1, 4, 4]]], [2]),
            ("shade", [[["a", "c", 1], ["a", "b", 1], ["b", "d", 1],
                        ["c", "d", 1]], "a", "d"], ["a", "b", "d"]),
            ("finish", [[2, 4, 6], [[0, 1], [1, 0]]], None),
            ("carousel", [4, [[1, 4, 3], [3, 2, 1]]], [4, 3, 2]),
            ("queue", [0, [[-1, 1], [1, 1]]], None),
            ("trolley", [["S9E", "000"]], [0, "DRRU"]),
            ("dryer", [[[3, 1], [1, 3]]], [5, 9, [1, 0]]),
            ("rush", [[[0, 6, 6, 1], [1, 1, 2, 10]]], [2, 8, [1, 0]]),
            ("roster", [[2, 2], [[0], [0]]], None),
            ("crane", [["AA", "", ""], ["", "A", "A"]], [[0, 1], [0, 2]]),
        ])

    def test_allocation_and_stock(self):
        self.check_cases([
            ("shares", [2, [2, 1, 1]], [0, 1, 1]),
            ("twins", [[[2, 3], [4, 5]], [[4, 5], [2, 3]]], [1, 0]),
            ("bath", [6, 1, [[3, 0, 2], [3, 2, 2], [3, 1, 2]]], [0, 2]),
            ("portions", [5, [2, 2, 2]], [2, 2, 1]),
            ("depot", [[[-4, 3], [2, 3]]], [-4, 2, 18]),
            ("reconcile", [["x", "y"], ["y", "x"]], [[0, 1]]),
            ("recipe", [[["a", 2]], {"a": [["a", 0], ["b", 2]]}], {"b": 4}),
            ("mixer", [[1, 1], [[1, 1, 1, 1], [1, 1, 1, 1]]], [0, 1]),
            ("pipes", [[1, 1, 1], [[0, 1, 1], [1, 2, 1]]], None),
            ("stockroom", [2, ["b", "a", "c", "b"]], [3, ["a"]]),
        ])

    def test_eight_interchangeable_jobs(self):
        order = list(range(8))
        self.check_cases([
            ("blades", [0, [0] * 8, [[0]]], [0, order]),
            ("dryer", [[[1, 1]] * 8], [9, 44, order]),
            ("rush", [[[0, 1, 8, 1]] * 8], [0, 8, order]),
            ("twins", [[[1, 0]] * 8, [[1, 0]] * 8], order),
        ])
