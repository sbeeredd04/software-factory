import unittest
import bikes


class Original(unittest.TestCase):
    def test_reassign(self):
        events = [("e", "oak", 3), ("b", "ash", 4), ("e", "ash", 5), ("b", "", 0)]
        self.assertEqual(bikes.intake(events), {"e": ("ash", 5, 3)})
        self.assertEqual(bikes.nearby(events, "ash"), ["e"])
