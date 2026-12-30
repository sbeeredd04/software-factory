import unittest

import common
import north
import south


class Corrections(unittest.TestCase):
    def test_latest_revision_ties(self):
        rows = [("b", 1, 0), ("a", 2, 9), ("b", 3, 7), ("b", 3, 5),
                ("c", 1, 2), ("b", 3, 4), ("b", 2, 6)]
        for sealed, level in [(True, 7), (False, 4)]:
            with self.subTest(sealed=sealed):
                self.assertEqual(list(common.snapshot(rows, sealed).items()),
                                 [("b", level), ("a", 9), ("c", 2)])
                self.assertEqual(north.profile(rows, sealed), [9, level, 2])
                self.assertEqual(south.changes(rows, sealed), [level - 9, 2 - level])
