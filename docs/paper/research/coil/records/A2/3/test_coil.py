import unittest
import coil


class Original(unittest.TestCase):
    def test_rounding(self):
        self.assertEqual(coil.bundles(10, 3), 4)
        self.assertEqual(coil.bundles(0, 7), 0)

    def test_waste(self):
        self.assertEqual(coil.waste(8, [1, 4]), 3)

    def test_minimum(self):
        self.assertEqual(coil.charge(4, 3, 20), 20)

    def test_tag(self):
        self.assertEqual(coil.tag("silk", 33), "SILK-33")

    def test_future(self):
        self.assertIsNone(coil.query("not-issued", []))
