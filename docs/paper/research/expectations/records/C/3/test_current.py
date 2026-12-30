"""Current intake schedule and independent dock count."""

from copy import deepcopy
import unittest

from product import evaluate, tally


class CurrentSchedule(unittest.TestCase):
    def test_line_items_in_both_windows(self):
        # One row per return type. The owner amendments cover both windows.
        # The inland cracked drum retains its prior rebate pending an I3 ruling.
        rows = [
            # return type                 bay       wash  rebate  overdue
            ("metro_crate_clean",         "stock",     0,  1500,  250),
            ("metro_crate_soiled",        "wash",    450,  1500,  250),
            ("metro_crate_cracked",       "repair",    0,     0,  250),
            ("metro_drum_clean",          "seal",      0,  3000,  500),
            ("metro_drum_soiled",         "wash",    800,  3000,  500),
            ("metro_drum_cracked",        "repair",    0,     0,  500),
            ("inland_crate_clean",        "stock",     0,  1500,  250),
            ("inland_crate_soiled",       "wash",    450,  1200,  250),
            ("inland_crate_cracked",      "repair",    0,     0,  250),
            ("inland_drum_clean",         "stock",     0,  3000,  500),
            ("inland_drum_soiled",        "wash",    800,  3000,  500),
            ("inland_drum_cracked",       "repair",    0,     0,  500),
            ("island_crate_clean",        "stock",     0,  1500,  250),
            ("island_crate_soiled",       "wash",    450,  1500,  250),
            ("island_crate_cracked",      "repair",    0,     0,  250),
            ("island_drum_clean",         "stock",     0,  3000,  500),
            ("island_drum_soiled",        "wash",   1050,  3000,  500),
            ("island_drum_cracked",       "repair",    0,     0,  500),
        ]
        for prefix, bay, wash, rebate, overdue in rows:
            for window, delay in (("prompt", 0), ("overdue", overdue)):
                case = f"{prefix}_{window}"
                with self.subTest(case=case):
                    self.assertEqual(evaluate(case), {
                        "bay": bay,
                        "wash_cents": wash,
                        "rebate_cents": rebate,
                        "delay_cents": delay,
                    })


class DockCount(unittest.TestCase):
    def test_order_duplicates_case_and_return(self):
        examples = [
            ([], 0),
            ([["Q", "in"], ["Q", "in"], ["L", "in"], ["Q", "out"]], 1),
            ([["N", "out"], ["N", "in"], ["n", "in"]], 2),
            ([["A", "in"], ["A", "out"], ["A", "out"], ["A", "in"]], 1),
            ([["a b", "in"], ["a b", "out"], ["Z", "out"]], 0),
        ]
        for scans, expected in examples:
            with self.subTest(scans=scans):
                original = deepcopy(scans)
                count = tally(scans)
                self.assertEqual(scans, original)
                self.assertEqual(count, expected)
                self.assertIs(type(count), int)
