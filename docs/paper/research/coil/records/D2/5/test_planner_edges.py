"""Additional backlog examples covering ties, infeasible jobs and boundaries."""

import copy
import unittest

import coil


class PlannerEdges(unittest.TestCase):
    def test_planner_boundaries(self):
        cases = [
            ("clean", [9, [[-1, 2], [1, 3], [5, 6], [6, 10]]], [[3, 5]]),
            ("panel", [["##", "##"]], None),
            ("plaid", [9, [[2, 4]], 2, 2, 0], [0, 4, 6]),
            ("seam", [8, [[4, 5]], 4, 4], None),
            ("bins", [6, [6, 7], 0], None),
            ("splice", [5, 0, [[6, 1], [5, 1], [5, 1]]], [1]),
            ("blades", [0, [0, 0, 0], [[0]]], [0, [0, 1, 2]]),
            ("shares", [2, [3, 2, 1]], [0, 1, 1]),
            ("loom", [[[0, 1, 2], [1, 2, 3], [0, 2, 5]]], [2]),
            ("shade", [[], "blue", "blue"], ["blue"]),
            ("finish", [[1, 1, 2], [[1, 0], [0, 1]]], None),
            ("twins", [[[1, 0], [1, 0]], [[1, 0], [1, 1]]], [0, 1]),
            ("bath", [2, 1, [[1, 1, 0], [1, 2, 0], [2, 1, 0]]], [0, 1]),
            ("portions", [1, [1, 1, 1]], [1, 0, 0]),
            ("depot", [[]], None),
            ("shrink", [1, [[1, 2, 1], [1, 2, 0]]], 6),
            ("repairs", [[1, 2], [[1, 2, 1], [2, 3, 1], [1, 3, 2]]], [2]),
            ("carousel", [3, [[2, 3, 5]]], [5, 0, 3]),
            ("queue", [0, [[-1, 1], [1, 1]]], None),
            ("reconcile", [["x", "x"], ["x"]], [[0, 0]]),
            ("recipe", [[["a", 1]], {"a": [["a", 0], ["b", 4]]}], {"b": 4}),
            ("recipe", [[["x", 2]], {"x": [["x", 1]]}], None),
            ("trolley", [["S#E"]], None),
            ("folds", [[1, 2, 3, 4], [3]], [7, 2, 1]),
            ("stencil", [["."], [".."]], None),
            ("dryer", [[]], [0, 0, []]),
            ("rush", [[]], [0, 0, []]),
            ("roster", [[2], [[0], [0]]], None),
            ("mixer", [[2, 0], [[2, 0, 1, 1], [2, 0, 1, 1]]], [0, 1]),
            ("pipes", [[1, 1, 1], [[0, 1, 3], [0, 2, 3]]], None),
            ("bundles", [[], 0], []),
            ("stockroom", [2, ["b", "a", "c", "c"]], [3, ["a"]]),
            ("crane", [["AA", "", ""], ["", "AA", ""]], [[0, 1], [0, 1]]),
        ]
        for name, data, expected in cases:
            with self.subTest(name=name, data=data):
                original = copy.deepcopy(data)
                self.assertEqual(coil.query(name, data), expected)
                self.assertEqual(data, original)
