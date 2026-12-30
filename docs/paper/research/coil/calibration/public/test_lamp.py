import unittest
from lamp import exposure, priority


class LampTests(unittest.TestCase):
    def test_exposure(self):
        self.assertEqual(exposure(35, 12), 420)

    def test_priority(self):
        self.assertEqual(priority(40, 50, False), "normal")
        self.assertEqual(priority(60, 50, True), "check")
