"""Ledger reports must agree on identity, validation and callback order."""

import unittest

import ledger


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.first = {"payment": "B", "op": "x", "receipt": "r1", "cents": 40}
        self.second = dict(self.first, payment="A", receipt="r2")
        self.third = dict(self.second, op="a", receipt="r3")
        self.largest = dict(self.first, payment="Z", receipt="r4", cents=50)
        self.events = [
            self.first, self.second, self.second.copy(), self.third,
            self.first.copy(), self.second.copy(), self.largest, self.largest.copy(),
        ]
        self.before = [event.copy() for event in self.events]

    def tearDown(self):
        self.assertEqual(self.events, self.before)

    def test_pending_uses_both_fields_and_preserves_expected_order(self):
        expected = [("Z", "a"), ("B", "x"), ("A", "a"), ("B", "a"), ("A", "b")]
        original = expected.copy()
        self.assertEqual(ledger.pending(expected, self.events), [("Z", "a"), ("B", "a"), ("A", "b")])
        self.assertEqual(expected, original)
        result = ledger.pending(expected, [])
        self.assertEqual(result, expected)
        result.clear()
        self.assertEqual(expected, original)

    def test_adjustments_rank_unique_copies_before_limiting(self):
        ranked = [self.largest, self.third, self.second, self.first]
        self.assertEqual(ledger.adjustments(self.events, 0), [])
        self.assertEqual(ledger.adjustments(self.events, 2), ranked[:2])
        result = ledger.adjustments(self.events, 10)
        self.assertEqual(result, ranked)
        for event in result:
            event["cents"] = 1

    def test_audit_keeps_every_replay_in_arrival_order(self):
        self.assertEqual(ledger.audit(self.events), ["r2", "r1", "r2", "r4"])
        self.assertEqual(ledger.audit(ledger.unique(self.events)), [])

    def test_empty_inputs(self):
        self.assertEqual(ledger.pending([], []), [])
        self.assertEqual(ledger.adjustments([], 1), [])
        self.assertEqual(ledger.audit([]), [])

    def test_late_conflicts_invalidate_even_empty_results(self):
        for change in ({"cents": 41}, {"receipt": "new"}, {"op": "z"}, {"payment": "Y"}):
            events = self.events + [dict(self.first, **change)]
            for function, args in (
                (ledger.pending, ([], events)),
                (ledger.adjustments, (events, 0)),
                (ledger.adjustments, (events, 1)),
                (ledger.audit, (events,)),
            ):
                with self.subTest(report=function.__name__, change=change):
                    with self.assertRaises(ValueError):
                        function(*args)
