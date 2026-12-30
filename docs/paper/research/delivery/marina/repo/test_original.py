import unittest
import dispatch


class TestBoard(unittest.TestCase):
    def test_priority(self):
        events = [(4, True), (3, True), (4, False), (4, True)]
        self.assertEqual(dispatch.waiting(events), [3, 4])
        self.assertEqual(dispatch.assigned(events, 1), [3])

    def test_no_duplicate_position(self):
        self.assertEqual(dispatch.waiting([(5, True), (5, True)]), [5])
