from unittest import TestCase
from channel import shortage


class Counts(TestCase):
    def test_shortage(self):
        self.assertEqual(shortage([2, -3, -4, 1]), 7)
        self.assertEqual(shortage([]), 0)
