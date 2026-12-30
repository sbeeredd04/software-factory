"""Ferry archive reports over all signed transactions."""

import unittest

import archive


class ArchiveTests(unittest.TestCase):
    rows = (
        ("B", 2, "z", -3),
        ("A", 4, "b", -5),
        ("B", 4, "c", 3),
        ("A", 1, "y", 4),
        ("A", 1, "x", -2),
        ("A", 5, "a", 1),
        ("C", 1, "e", 5),
        ("C", 1, "d", -5),
    )

    def test_totals_and_leaders_include_zeros_and_break_ties_by_account(self):
        self.assertEqual(archive.totals(self.rows), [("A", -2), ("B", 0), ("C", 0)])
        self.assertEqual(archive.leaders(self.rows, 0), [])
        self.assertEqual(archive.leaders(self.rows, 1), [("B", 0)])
        self.assertEqual(archive.leaders(self.rows, 5), [("B", 0), ("C", 0), ("A", -2)])

    def test_equal_deltas_with_different_references_both_count(self):
        rows = [("B", 0, "q", 3), ("A", -2, "r", 5), ("B", 0, "s", 3)]
        snapshot = rows.copy()
        self.assertEqual(archive.leaders(rows, 2), [("B", 6), ("A", 5)])
        self.assertEqual(archive.daily(rows), [("A", -2, 5), ("B", 0, 6)])
        self.assertEqual(rows, snapshot)

    def test_daily_activity_and_closing_are_distinct(self):
        self.assertEqual(archive.daily(self.rows), [
            ("A", 1, 2), ("A", 4, -5), ("A", 5, 1),
            ("B", 2, -3), ("B", 4, 3), ("C", 1, 0),
        ])
        self.assertEqual(archive.closing(self.rows), [
            ("A", 1, 2), ("A", 4, -3), ("A", 5, -2),
            ("B", 2, -3), ("B", 4, 0), ("C", 1, 0),
        ])

    def test_losses_ignore_intraday_dips_and_recovery_to_zero(self):
        self.assertEqual(archive.overdrafts(self.rows), [
            ("A", 4, -3), ("A", 5, -2), ("B", 2, -3),
        ])
        self.assertEqual(archive.first_loss(self.rows), [("A", 4), ("B", 2)])

    def test_window_keeps_input_order_and_excludes_end(self):
        self.assertEqual(archive.window(self.rows, 2, 5), list(self.rows[:3]))
        self.assertEqual(archive.window(self.rows, 4, 4), [])

    def test_all_internal_gaps_are_per_account(self):
        self.assertEqual(archive.gaps(self.rows), [("A", 2), ("A", 3), ("B", 3)])

    def test_statements_accumulate_by_day_then_reference_per_account(self):
        self.assertEqual(archive.statements(self.rows), [
            ("A", 1, "x", -2), ("A", 1, "y", 2), ("A", 4, "b", -3),
            ("A", 5, "a", -2), ("B", 2, "z", -3), ("B", 4, "c", 0),
            ("C", 1, "d", -5), ("C", 1, "e", 0),
        ])

    def test_export_orders_by_reference_regardless_of_day(self):
        self.assertEqual(archive.export(self.rows), [
            ("A", "a", 1), ("A", "b", -5), ("A", "x", -2), ("A", "y", 4),
            ("B", "c", 3), ("B", "z", -3), ("C", "d", -5), ("C", "e", 5),
        ])

    def test_empty_source(self):
        for report in (
            archive.totals, archive.daily, archive.closing, archive.overdrafts,
            archive.first_loss, archive.gaps, archive.statements, archive.export,
        ):
            with self.subTest(report=report.__name__):
                self.assertEqual(report([]), [])
        self.assertEqual(archive.window([], 1, 2), [])
        self.assertEqual(archive.leaders([], 1), [])
