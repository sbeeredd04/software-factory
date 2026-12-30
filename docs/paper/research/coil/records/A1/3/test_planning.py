import unittest
from coil import query


class Planning(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(query("seam", [10, [], 3, 6]), [4])
        self.assertEqual(query("clean", [8, [[2,5]]]), [[0,2],[5,8]])
        self.assertEqual(query("folds", [[1,2,3,4,5],[2]]), [5,5,5])
