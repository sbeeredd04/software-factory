import unittest

import museum


class Floor(unittest.TestCase):
    def test_move(self):
        history = [("b","x"), ("a","x"), ("a","y"), ("b","")]
        self.assertEqual(museum.display(history), {"a": ("y", 3)})
        self.assertEqual(museum.works(history, "x"), [])
