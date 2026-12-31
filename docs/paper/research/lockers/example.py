# run: python3 -B -m unittest -q test_release
# at: test_release.py
import unittest

from release import release


class ReleaseTest(unittest.TestCase):
    def test_release(self):
        shared = [("North", 1, "Red", True), ("South", 1, "Blue", True)]
        released = release(shared, "North", 1)
        self.assertEqual(
            (released is not shared, released),
            (True, [("North", 1, "Red", False), ("South", 1, "Blue", True)]),
        )

        display = [("North", 3, "Green", True), ("North", 2, "Gold", True)]
        released = release(display, "North", 2)
        self.assertEqual(
            (released is not display, released),
            (True, [("North", 3, "Green", True), ("North", 2, "Gold", False)]),
        )
