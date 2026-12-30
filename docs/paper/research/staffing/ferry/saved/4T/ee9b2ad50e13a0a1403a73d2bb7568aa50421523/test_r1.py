"""Regression checks for callback identity across Ferry reports."""

import unittest

import ledger


class CallbackTests(unittest.TestCase):
    def setUp(self):
        self.first = {"payment": "P7", "op": "A", "receipt": "R1", "cents": 215}
        self.other = dict(self.first, payment="P3", receipt="R2")
        self.second = dict(self.first, op="B", receipt="R3", cents=35)
        self.events = [
            self.first,
            self.other,
            self.first.copy(),
            self.second,
            self.second.copy(),
            self.other.copy(),
        ]

    def test_unique_retains_first_seen_order_and_detaches_records(self):
        before = [event.copy() for event in self.events]
        result = ledger.unique(self.events)
        self.assertEqual(result, [self.first, self.other, self.second])
        for event in result:
            event["cents"] = 1
        self.assertEqual(self.events, before)

    def test_reports_share_adjustment_identity(self):
        before = [event.copy() for event in self.events]
        self.assertEqual(ledger.balance(self.events, "P7"), 250)
        self.assertEqual(ledger.balance(self.events, "P3"), 215)
        self.assertEqual(ledger.staff(self.events), [("P3", 1, 215), ("P7", 2, 250)])
        self.assertEqual(
            ledger.export(self.events),
            [("P7", "A", 215), ("P3", "A", 215), ("P7", "B", 35)],
        )
        self.assertEqual(self.events, before)

    def test_every_report_rejects_conflicts_anywhere_in_input(self):
        for change in ({"cents": 216}, {"receipt": "R4"}, {"op": "C"}, {"payment": "P8"}):
            events = [*self.events, dict(self.first, **change)]
            before = [event.copy() for event in events]
            for report, args in (
                (ledger.unique, ()),
                (ledger.balance, ("P3",)),
                (ledger.staff, ()),
                (ledger.export, ()),
            ):
                with self.subTest(report=report.__name__, change=change):
                    with self.assertRaises(ValueError):
                        report(events, *args)
                    self.assertEqual(events, before)

    def test_preserve_banner(self):
        self.assertEqual(ledger.banner(), "Refnud console")
