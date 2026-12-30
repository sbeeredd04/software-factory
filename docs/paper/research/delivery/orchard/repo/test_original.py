import unittest
import orchard


class Lines(unittest.TestCase):
    def test_no_negative_carry(self):
        self.assertEqual(orchard.stock([("z",-6),("z",2),("b",0)]),{"z":2,"b":0})

    def test_ready(self):
        self.assertEqual(orchard.ready([("y",3),("a",5),("a",-2)],3), ["a","y"])
