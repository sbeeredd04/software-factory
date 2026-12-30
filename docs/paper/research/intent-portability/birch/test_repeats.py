import unittest

import attendance


class Repeats(unittest.TestCase):
    def test_every_repeat_keeps_its_position_in_the_original_list(self):
        scans = ["A", "B", "B", "A", "B"]
        self.assertEqual(attendance.repeats(scans), [("B", 3), ("A", 4), ("B", 5)])

    def test_no_repeats(self):
        self.assertEqual(attendance.repeats([]), [])
        self.assertEqual(attendance.repeats(["A", "B"]), [])
