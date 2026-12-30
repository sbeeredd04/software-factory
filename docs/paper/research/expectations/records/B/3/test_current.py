"""Current reading room policy, including the last agreed check-in rule."""
from copy import deepcopy
from itertools import product
import unittest

from product import evaluate, tally


class BookingTerms(unittest.TestCase):
    def test_all_valid_requests(self):
        # Columns are adult, junior and scholar. Rows pair slot length
        # with notice in days for the three memberships.
        schedule = {
            ("archive", "weekday"): (45, (7, 3, 7)),
            ("archive", "weekend"): (45, (7, 3, 7)),
            ("quiet", "weekday"): (60, (7, 3, 21)),
            ("quiet", "weekend"): (90, (7, 3, 14)),
            ("study", "weekday"): (90, (7, 3, 21)),
            ("study", "weekend"): (90, (7, 3, 14)),
        }
        pages = {"morning": (10, 5, 20), "evening": (10, 5, 10)}
        members = ("adult", "junior", "scholar")
        for (room, day), period, index in product(schedule, pages, range(len(members))):
            case = "_".join((room, members[index], day, period))
            minutes, days = schedule[room, day]
            # B3 still applies while the D1/D2 decision is pending.
            check_in = ("kiosk", "desk", "kiosk")[index]
            with self.subTest(case=case):
                self.assertEqual(evaluate(case), {
                    "slot_minutes": minutes,
                    "advance_days": days[index],
                    "check_in": "desk" if room == "archive" else check_in,
                    "print_pages": 0 if room == "archive" else pages[period][index],
                })


class DailyReport(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(tally([]), 0)

    def test_example(self):
        self.assertEqual(tally([["booked", 45], ["cancelled", 60], ["checked_in", 30]]), 75)

    def test_duplicates_partial_slots_and_unchanged_input(self):
        items = [
            ["booked", 13], ["checked_in", 8], ["no_show", 72],
            ["booked", 13], ["cancelled", 14], ["checked_in", 0],
        ]
        original = deepcopy(items)
        self.assertEqual(tally(items), 34)
        self.assertEqual(items, original)

    def test_no_commitments(self):
        self.assertEqual(tally([["no_show", 35], ["cancelled", 60]]), 0)
