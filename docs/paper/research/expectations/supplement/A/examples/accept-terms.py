# run: python3 -B -m unittest test_frozen_terms.py
# at: test_frozen_terms.py
import unittest

from product import evaluate, tally


class BookingChanges(unittest.TestCase):
    def test_scholar_advance(self):
        self.assertEqual(evaluate("archive_scholar_weekday_evening")["advance_days"], 7)
        self.assertEqual(evaluate("quiet_scholar_weekday_evening")["advance_days"], 21)

    def test_evening_pages(self):
        self.assertEqual(evaluate("quiet_scholar_weekday_evening")["print_pages"], 10)
        self.assertEqual(evaluate("quiet_junior_weekend_evening")["print_pages"], 5)

    def test_committed_minutes(self):
        self.assertEqual(tally([["booked", 45], ["cancelled", 60], ["checked_in", 30]]), 75)
