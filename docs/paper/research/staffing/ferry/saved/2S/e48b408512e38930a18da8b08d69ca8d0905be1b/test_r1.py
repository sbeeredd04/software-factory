"""Replay and conflict handling for every Ferry report."""

import unittest

import ledger


class AdjustmentTests(unittest.TestCase):
    def setUp(self):
        self.first = {"payment": "P7", "op": "A", "receipt": "R1", "cents": 215}
        self.other_payment = dict(self.first, payment="P3", receipt="R2")
        self.other_op = dict(self.first, op="B", receipt="R3", cents=60)
        self.events = [
            self.first,
            self.other_payment,
            self.first.copy(),
            self.other_op,
            self.other_op.copy(),
            self.other_payment.copy(),
        ]
        self.original = [event.copy() for event in self.events]

    def test_unique_preserves_first_seen_order_and_detaches_every_record(self):
        result = ledger.unique(iter(self.events))
        self.assertEqual(result, [self.first, self.other_payment, self.other_op])
        self.assertEqual(ledger.unique(result), result)
        for event in result:
            event["cents"] = 1
        self.assertEqual(self.events, self.original)

    def test_reports_count_each_payment_and_operation_once(self):
        self.assertEqual(ledger.balance(iter(self.events), "P7"), 275)
        self.assertEqual(ledger.balance(self.events, "P3"), 215)
        self.assertEqual(ledger.balance(self.events, "missing"), 0)
        self.assertEqual(ledger.staff(self.events), [("P3", 1, 215), ("P7", 2, 275)])
        self.assertEqual(
            ledger.export(self.events),
            [("P7", "A", 215), ("P3", "A", 215), ("P7", "B", 60)],
        )
        self.assertEqual(self.events, self.original)

    def test_all_reports_reject_conflicts_even_outside_selected_payment(self):
        for change in (
            {"cents": 216},
            {"receipt": "R4"},
            {"op": "C"},
            {"payment": "P9"},
            {"payment": "P9", "op": "C"},
        ):
            bad = dict(self.first, **change)
            for report, args in (
                (ledger.unique, ()),
                (ledger.balance, ("P7",)),
                (ledger.balance, ("P3",)),
                (ledger.balance, ("missing",)),
                (ledger.staff, ()),
                (ledger.export, ()),
            ):
                with self.subTest(change=change, report=report.__name__, args=args):
                    batch = self.events + [bad.copy()]
                    with self.assertRaises(ValueError):
                        report(batch, *args)
                    self.assertEqual(batch, self.original + [bad])
