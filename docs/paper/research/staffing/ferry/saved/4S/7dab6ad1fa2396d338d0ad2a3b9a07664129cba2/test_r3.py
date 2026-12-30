"""Both Ferry exporters support old and new consumers together."""

import unittest

import archive
import ledger


class ExportVersionTests(unittest.TestCase):
    def test_schema_and_empty_exports(self):
        for module in (ledger, archive):
            with self.subTest(module=module.__name__):
                self.assertEqual(module.SCHEMA, 2)
                self.assertEqual(module.export([], 1), [])
                self.assertEqual(module.export([], 2), [])

    def test_ledger_versions_keep_first_seen_order_after_replays(self):
        a = {"payment": "B", "op": "x", "receipt": "z", "cents": 7}
        b = dict(a, payment="A", receipt="a")
        c = dict(a, op="y", receipt="b", cents=4)
        events = [a, b, a.copy(), c, b.copy()]
        before = [event.copy() for event in events]
        v1 = [("B", "x", 7), ("A", "x", 7), ("B", "y", 4)]
        self.assertEqual(ledger.export(events), v1)
        self.assertEqual(ledger.export(events, version=1), v1)
        self.assertEqual(ledger.export(iter(events), version=2), [
            ("z", "B", "x", 7), ("a", "A", "x", 7), ("b", "B", "y", 4),
        ])
        self.assertEqual(events, before)

    def test_ledger_conflicts_apply_to_both_versions(self):
        first = {"payment": "B", "op": "x", "receipt": "z", "cents": 7}
        for version in (1, 2):
            for change in ({"cents": 9}, {"receipt": "y"}, {"op": "new"}):
                with self.subTest(version=version, change=change):
                    with self.assertRaises(ValueError):
                        ledger.export([first, first.copy(), dict(first, **change)], version)

    def test_archive_version_two_orders_by_account_day_and_reference(self):
        rows = [("B", 0, "m", 4), ("A", 4, "a", 0), ("A", 1, "z", -3), ("A", 1, "b", 2)]
        before = rows.copy()
        v1 = [("A", "a", 0), ("A", "b", 2), ("A", "z", -3), ("B", "m", 4)]
        self.assertEqual(archive.export(rows), v1)
        self.assertEqual(archive.export(rows, version=1), v1)
        self.assertEqual(archive.export(rows, version=2), [
            ("b", "A", 1, 2), ("z", "A", 1, -3), ("a", "A", 4, 0), ("m", "B", 0, 4),
        ])
        self.assertEqual(rows, before)

    def test_unsupported_versions_even_on_empty_input(self):
        for module in (ledger, archive):
            for version in (0, -1, 3, "2", None, True, 2.0):
                with self.subTest(module=module.__name__, version=version):
                    with self.assertRaises(ValueError):
                        module.export([], version=version)
