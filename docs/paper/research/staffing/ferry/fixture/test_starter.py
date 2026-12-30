"""Baseline checks for Ferry credit reports."""

import unittest

import ledger


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.events = [
            {"payment": "P7", "op": "A", "receipt": "R1", "cents": 215},
            {"payment": "P3", "op": "B", "receipt": "R2", "cents": 60},
            {"payment": "P9", "op": "C", "receipt": "R3", "cents": 1},
        ]

    def test_unique_keeps_input_order(self):
        self.assertEqual(ledger.unique(self.events), self.events)

    def test_unique_returns_independent_records(self):
        result = ledger.unique(self.events)
        result[0]["cents"] = 100
        self.assertEqual(self.events[0]["cents"], 215)

    def test_unique_empty(self):
        self.assertEqual(ledger.unique([]), [])

    def test_balance_selects_requested_payment(self):
        self.assertEqual(ledger.balance(self.events, "P3"), 60)

    def test_balance_missing_payment(self):
        self.assertEqual(ledger.balance(self.events, "P8"), 0)

    def test_balance_one_cent(self):
        self.assertEqual(ledger.balance(self.events, "P9"), 1)

    def test_staff_sorted_by_payment(self):
        self.assertEqual(
            ledger.staff(self.events),
            [("P3", 1, 60), ("P7", 1, 215), ("P9", 1, 1)],
        )

    def test_staff_empty(self):
        self.assertEqual(ledger.staff([]), [])

    def test_export_fields_in_input_order(self):
        self.assertEqual(
            ledger.export(self.events),
            [("P7", "A", 215), ("P3", "B", 60), ("P9", "C", 1)],
        )

    def test_export_empty(self):
        self.assertEqual(ledger.export([]), [])


if __name__ == "__main__":
    unittest.main()
