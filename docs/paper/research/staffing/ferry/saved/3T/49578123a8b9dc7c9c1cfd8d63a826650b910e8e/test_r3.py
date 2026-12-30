"""Check the two export schemas and compatibility with default callers."""

import unittest

import archive
import ledger


class ExportTests(unittest.TestCase):
    def test_both_modules_support_version_two(self):
        for module in (ledger, archive):
            with self.subTest(module=module.__name__):
                self.assertEqual(module.SCHEMA, 2)
                self.assertEqual(module.export([], version=2), [])

    def test_ledger_versions_keep_first_seen_order_and_skip_replays(self):
        first = {"payment": "P7", "op": "Y", "receipt": "z", "cents": 2}
        other = dict(first, payment="P3", receipt="a", cents=5)
        last = dict(first, op="A", receipt="b", cents=1)
        events = [first, other, first.copy(), last, other.copy()]
        before = [event.copy() for event in events]
        v1 = [("P7", "Y", 2), ("P3", "Y", 5), ("P7", "A", 1)]
        self.assertEqual(ledger.export(events), v1)
        self.assertEqual(ledger.export(events, 1), v1)
        self.assertEqual(
            ledger.export(iter(events), version=2),
            [("z", "P7", "Y", 2), ("a", "P3", "Y", 5), ("b", "P7", "A", 1)],
        )
        self.assertEqual(events, before)

    def test_ledger_rejects_conflicts_in_both_versions(self):
        first = {"payment": "P7", "op": "A", "receipt": "r", "cents": 5}
        for version in (1, 2):
            for change in ({"payment": "P3"}, {"op": "B"}, {"receipt": "s"}, {"cents": 6}):
                with self.subTest(version=version, change=change):
                    with self.assertRaises(ValueError):
                        ledger.export([first, first.copy(), dict(first, **change)], version)

    def test_archive_sorts_by_account_then_day_then_ref_only_in_v2(self):
        rows = [("B", -2, "a", 4), ("A", 3, "b", 0), ("A", 1, "z", -5), ("A", 1, "t", -5)]
        before = rows.copy()
        v1 = [("A", "b", 0), ("A", "t", -5), ("A", "z", -5), ("B", "a", 4)]
        self.assertEqual(archive.export(rows), v1)
        self.assertEqual(archive.export(rows, version=1), v1)
        self.assertEqual(
            archive.export(rows, 2),
            [("t", "A", 1, -5), ("z", "A", 1, -5), ("b", "A", 3, 0), ("a", "B", -2, 4)],
        )
        self.assertEqual(rows, before)

    def test_unknown_versions_raise_even_for_empty_batches(self):
        for module in (ledger, archive):
            for version in (0, -1, 3, "2", True, 1.0, None):
                with self.subTest(module=module.__name__, version=version):
                    with self.assertRaises(ValueError):
                        module.export([], version=version)
