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
