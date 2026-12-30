"""Archive reports over interleaved transactions in arrival order."""

import unittest

import archive


class ArchiveTests(unittest.TestCase):
    rows = (
        ("b", 3, "f", 1),
        ("a", 4, "h", -3),
        ("b", 0, "z", 3),
        ("c", -2, "q", -1),
        ("a", 1, "k", 2),
        ("b", 1, "w", -3),
        ("d", 4, "n", 5),
        ("a", 7, "a", 1),
        ("b", 0, "y", -2),
    )

    def test_totals_and_ranked_cutoffs(self):
        self.assertEqual(archive.totals(self.rows), [("a", 0), ("b", -1), ("c", -1), ("d", 5)])
        ranked = [("d", 5), ("a", 0), ("b", -1), ("c", -1)]
        for n in (0, 1, 3, 10):
            with self.subTest(n=n):
                self.assertEqual(archive.leaders(iter(self.rows), n), ranked[:n])

    def test_day_totals_and_active_closings(self):
        self.assertEqual(archive.daily(self.rows), [
            ("a", 1, 2), ("a", 4, -3), ("a", 7, 1),
            ("b", 0, 1), ("b", 1, -3), ("b", 3, 1),
            ("c", -2, -1), ("d", 4, 5),
        ])
        self.assertEqual(archive.closing(self.rows), [
            ("a", 1, 2), ("a", 4, -1), ("a", 7, 0),
            ("b", 0, 1), ("b", 1, -2), ("b", 3, -1),
            ("c", -2, -1), ("d", 4, 5),
        ])

    def test_losses_use_closing_balance_only(self):
        self.assertEqual(archive.overdrafts(self.rows), [
            ("a", 4, -1), ("b", 1, -2), ("b", 3, -1), ("c", -2, -1),
        ])
        self.assertEqual(archive.first_loss(self.rows), [("a", 4), ("b", 1), ("c", -2)])

    def test_window_preserves_input_order_and_original_rows(self):
        result = archive.window(self.rows, 0, 3)
        self.assertEqual(len(result), 4)
        for row, index in zip(result, (2, 4, 5, 8)):
            self.assertIs(row, self.rows[index])
        self.assertEqual(archive.window(self.rows, 0, 0), [])

    def test_gaps_are_internal_to_each_account(self):
        self.assertEqual(archive.gaps(self.rows), [
            ("a", 2), ("a", 3), ("a", 5), ("a", 6), ("b", 2),
        ])

    def test_statements_use_day_then_ref(self):
        self.assertEqual(archive.statements(self.rows), [
            ("a", 1, "k", 2), ("a", 4, "h", -1), ("a", 7, "a", 0),
            ("b", 0, "y", -2), ("b", 0, "z", 1), ("b", 1, "w", -2),
            ("b", 3, "f", -1), ("c", -2, "q", -1), ("d", 4, "n", 5),
        ])

    def test_export_ignores_day_in_ordering(self):
        self.assertEqual(archive.export(self.rows), [
            ("a", "a", 1), ("a", "h", -3), ("a", "k", 2),
            ("b", "f", 1), ("b", "w", -3), ("b", "y", -2),
            ("b", "z", 3), ("c", "q", -1), ("d", "n", 5),
        ])

    def test_equal_amounts_and_zero_activity_net(self):
        rows = [("a", 2, "r", 3), ("a", 2, "t", -6), ("a", 2, "s", 3)]
        original = rows.copy()
        self.assertEqual(archive.totals(rows), [("a", 0)])
        self.assertEqual(archive.daily(rows), [("a", 2, 0)])
        self.assertEqual(archive.closing(rows), [("a", 2, 0)])
        self.assertEqual(archive.statements(rows), [
            ("a", 2, "r", 3), ("a", 2, "s", 6), ("a", 2, "t", 0),
        ])
        self.assertEqual(rows, original)

    def test_empty_reports(self):
        for report in (archive.totals, archive.daily, archive.closing, archive.overdrafts,
                       archive.first_loss, archive.gaps, archive.statements, archive.export):
            with self.subTest(report=report.__name__):
                self.assertEqual(report([]), [])
        self.assertEqual(archive.window([], 1, 3), [])
        self.assertEqual(archive.leaders([], 3), [])
