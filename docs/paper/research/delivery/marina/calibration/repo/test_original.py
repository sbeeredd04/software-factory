import unittest
import house


class TestBoxOffice(unittest.TestCase):
    def test_capacity(self):
        self.assertEqual(house.margin(20, [4, 6]), 10)
