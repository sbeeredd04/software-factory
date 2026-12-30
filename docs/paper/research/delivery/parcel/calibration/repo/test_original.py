import unittest
from channel import printed


class Counts(unittest.TestCase):
    def test_printed(self):
        self.assertEqual(printed([1, -3, 2]), 3)
        self.assertEqual(printed([]), 0)
