import unittest
from coil import query


class Planning(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(query("seam", [10, [], 3, 6]), [4])
        self.assertEqual(query("clean", [8, [[2,5]]]), [[0,2],[5,8]])
        self.assertEqual(query("folds", [[1,2,3,4,5],[2]]), [5,5,5])
        self.assertEqual(query("bins", [8, [4, 4, 3], 1]), [[0], [1, 2]])
        edges = [["X","Y",2],["Y","Z",2],["Z","X",3]]
        self.assertEqual(query("shade", [edges,"X","Z"]), ["X","Y","Z"])
        self.assertEqual(query("trolley", [["S0","0E"]]), [0,"DR"])

    def test_assignments(self):
        self.assertEqual(query("roster", [[2,1],[[0,1],[0,1]]]), [0,1])
        self.assertEqual(query("mixer", [[2,0],[[1,0,1,2]]]), [2])
        self.assertEqual(query("pipes", [[1,1],[[0,1,5]]]), [0])
        self.assertEqual(query("bundles", [[1,2,3],2]), [2])
        self.assertEqual(query("stockroom", [1,["b","a","a"]]), [2,["b"]])
        self.assertEqual(query("crane", [["A","",""],["","A",""]]), [[0,1]])

    def test_remaining_queries(self):
        cases = [
            ("plaid", [10, [], 2, 3, 0], [0, 3, 6]),
            ("splice", [6, 1, [[3, 1], [4, 2]]], [0, 1]),
            ("blades", [0, [1, 0], [[0, 2], [2, 0]]], [2, [1, 0]]),
            ("loom", [[[0, 1, 1], [1, 2, 3]]], [0, 1]),
            ("finish", [[3, 4], [[0, 1]]], [3, 7]),
            ("twins", [[[1, 2]], [[2, 3]]], [0]),
            ("bath", [3, 0, [[2, 3, 2], [1, 4, 3]]], [1]),
            ("portions", [3, [1, 1]], [2, 1]),
            ("depot", [[[1, 1], [3, 1]]], [1, 3, 2]),
            ("shrink", [2, [[1, 2, 1]]], 6),
            ("repairs", [[1], [[0, 1, 0], [1, 2, 1]]], [1]),
            ("carousel", [5, [[4, 2, 1]]], [1, 4, 2]),
            ("shares", [3, [2, 2]], [1, 2]),
            ("queue", [0, [[3, 3], [2, 2]]], [1, 0]),
            ("reconcile", [["a", "a"], ["a"]], [[0, 0]]),
            ("recipe", [[["a", 2]], {"a": [["b", 3]]}], {"b": 6}),
            ("panel", [["..", "#."]], [0, 0, 1, 2]),
            ("stencil", [[".#"], ["#."]], [0, 180, 0, 0]),
            ("dryer", [[[2, 3]]], [5, 5, [0]]),
            ("rush", [[[1, 2, 2, 3]]], [3, 3, [0]]),
        ]
        for name, data, result in cases:
            with self.subTest(name=name):
                self.assertEqual(query(name, data), result)
