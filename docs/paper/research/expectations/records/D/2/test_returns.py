"""Checks for the current intake cycle and the independent dock count."""

import unittest
from copy import deepcopy

from product import evaluate, tally


class IntakeSchedule(unittest.TestCase):
    def test_all_pools_and_windows(self):
        # Each tuple lists the bay, wash charge and gross rebate from R1.
        standard = {
            "crate_clean": ("stock", 0, 1500),
            "crate_soiled": ("wash", 450, 1500),
            "crate_cracked": ("repair", 0, 0),
            "drum_clean": ("stock", 0, 3000),
            "drum_soiled": ("wash", 800, 3000),
            "drum_cracked": ("repair", 0, 0),
        }
        changes = {
            "metro": {"drum_clean": ("seal", 0, 3000)},
            "inland": {"crate_soiled": ("wash", 450, 1200)},
            "island": {"drum_soiled": ("wash", 1050, 3000)},
        }
        for pool, amendments in changes.items():
            for item, (bay, wash, rebate) in (standard | amendments).items():
                # Inland cracked drums keep the existing zero pending the I3 ruling.
                overdue = 250 if item.startswith("crate_") else 500
                for window, delay in (("prompt", 0), ("overdue", overdue)):
                    case = f"{pool}_{item}_{window}"
                    with self.subTest(case=case):
                        self.assertEqual(evaluate(case), {
                            "bay": bay,
                            "wash_cents": wash,
                            "rebate_cents": rebate,
                            "delay_cents": delay,
                        })


class DockCount(unittest.TestCase):
    def test_empty_dock(self):
        self.assertEqual(tally([]), 0)

    def test_duplicate_scans_and_absent_departures(self):
        scans = [["Q", "in"], ["Q", "in"], ["L", "in"], ["Q", "out"]]
        self.assertEqual(tally(scans), 1)
        self.assertEqual(tally(scans + [["Q", "out"], ["Z", "out"]]), 1)

    def test_case_sensitive_tags(self):
        self.assertEqual(tally([["N", "out"], ["N", "in"], ["n", "in"]]), 2)

    def test_returning_tag_and_unchanged_input(self):
        scans = [["Z", "in"], ["Z", "out"], ["A", "in"], ["Z", "in"]]
        original = deepcopy(scans)
        self.assertEqual(tally(scans), 2)
        self.assertEqual(scans, original)
        self.assertEqual(tally([["Z", "out"]]), 0)
