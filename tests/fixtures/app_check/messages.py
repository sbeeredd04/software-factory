"""The project's existing checks cover the two order messages."""

import unittest

from orders import issue


class TestMessages(unittest.TestCase):
    def test_first(self):
        self.assertEqual(issue(False)[0], "issued")

    def test_repeat(self):
        self.assertEqual(issue(True)[0], "duplicate")


if __name__ == "__main__":
    unittest.main()
