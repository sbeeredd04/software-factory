import unittest

from press import sheets
from tags import tag


class PressTests(unittest.TestCase):
    def test_standard_order(self):
        self.assertEqual(sheets(1), 2)
        self.assertEqual(sheets(5, proof=False), 10)

    def test_proof_sheets_are_added_once_per_order(self):
        self.assertEqual(sheets(1, proof=True), 5)
        self.assertEqual(sheets(80, proof=True), 163)


class TagTests(unittest.TestCase):
    def test_box_prefix(self):
        self.assertEqual(tag("A"), "Box-A")

    def test_code_preserves_zeros_and_case(self):
        self.assertEqual(tag("00aB123"), "Box-00aB123")


if __name__ == "__main__":
    unittest.main()
