# run: python3 -B -m unittest test_booking_example.py
# at: test_booking_example.py
import unittest

from product import evaluate, tally


class BookingExample(unittest.TestCase):
    def test_weekday_scholar(self):
        self.assertEqual(evaluate("archive_scholar_weekday_morning")["advance_days"], 7)
        self.assertEqual(evaluate("study_scholar_weekday_morning")["advance_days"], 21)

    def test_junior_evening(self):
        terms = evaluate("quiet_junior_weekend_evening")
        self.assertEqual(terms["slot_minutes"], 90)
        self.assertEqual(terms["print_pages"], 5)

    def test_committed_minutes(self):
        self.assertEqual(tally([["booked", 45], ["cancelled", 60], ["checked_in", 30]]), 75)
