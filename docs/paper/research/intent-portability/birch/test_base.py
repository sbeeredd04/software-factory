import unittest
from attendance import guests

class Guests(unittest.TestCase):
    def test_first_arrival(self):
        self.assertEqual(guests(["b","a","a","b"]),["b","a"])
