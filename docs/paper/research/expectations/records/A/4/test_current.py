"""Current board terms and committed minutes."""
from copy import deepcopy
from itertools import product
import unittest

from product import evaluate, tally


class BookingTerms(unittest.TestCase):
    def test_all_bookings(self):
        # Columns follow the order of days, then periods for the printing table.
        days = ("weekday", "weekend")
        periods = ("morning", "evening")
        slots = {"archive": (45, 45), "quiet": (60, 90), "study": (90, 90)}
        advance = {"adult": (7, 7), "junior": (3, 3), "scholar": (21, 14)}
        archive_advance = {"adult": 7, "junior": 3, "scholar": 7}
        pages = {"adult": (10, 10), "junior": (5, 5), "scholar": (20, 10)}

        for room, member, day, period in product(slots, advance, days, periods):
            case = "_".join((room, member, day, period))
            archive = room == "archive"
            with self.subTest(case=case):
                expected = {
                    "slot_minutes": slots[room][days.index(day)],
                    "advance_days": (archive_advance[member] if archive
                                     else advance[member][days.index(day)]),
                    # B3 remains in force until the owner settles D1 and D2.
                    "check_in": "kiosk" if not archive and member != "junior" else "desk",
                    "print_pages": 0 if archive else pages[member][periods.index(period)],
                }
                self.assertEqual(evaluate(case), expected)


class DailyReport(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(tally([]), 0)

    def test_ignored_statuses(self):
        self.assertEqual(tally([["no_show", 37], ["cancelled", 12]]), 0)

    def test_sample(self):
        self.assertEqual(tally([["booked", 45], ["cancelled", 60], ["checked_in", 30]]), 75)

    def test_duplicates_partial_and_zero_minutes_without_mutation(self):
        items = [
            ["checked_in", 11], ["booked", 7], ["cancelled", 7],
            ["checked_in", 11], ["no_show", 11], ["booked", 7], ["booked", 0],
        ]
        original = deepcopy(items)
        total = tally(items)
        self.assertEqual(items, original)
        self.assertIs(type(total), int)
        self.assertEqual(total, 36)
