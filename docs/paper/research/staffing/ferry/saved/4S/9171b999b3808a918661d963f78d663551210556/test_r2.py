"""Reports on verified Ferry adjustments and repeated observations."""

import unittest

import ledger


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.b = {"payment": "B", "op": "x", "receipt": "r1", "cents": 10}
        self.ay = dict(self.b, payment="A", op="y", receipt="r2")
        self.ax = dict(self.b, payment="A", receipt="r3")
        self.big = dict(self.b, payment="C", receipt="r4", cents=100)
        self.events = [
            self.b, self.ay, self.ay.copy(), self.ax, self.b.copy(),
            self.big, self.ay.copy(), self.big.copy(),
        ]
        self.original = [event.copy() for event in self.events]

    def tearDown(self):
        self.assertEqual(self.events, self.original)

    def test_pending_uses_both_keys_and_expected_order(self):
        expected = [("C", "y"), ("A", "x"), ("B", "y"), ("A", "y")]
        before = expected.copy()
        self.assertEqual(ledger.pending(expected, iter(self.events)), [("C", "y"), ("B", "y")])
        missing = ledger.pending(expected, [])
        self.assertEqual(missing, expected)
        missing.clear()
        self.assertEqual(expected, before)

    def test_adjustments_rank_unique_detached_records_before_cutoff(self):
        result = ledger.adjustments(iter(self.events), 3)
        self.assertEqual(result, [self.big, self.ax, self.ay])
        for item in result:
            item["cents"] = 1
        self.assertEqual(ledger.adjustments(self.events, 9), [self.big, self.ax, self.ay, self.b])
        self.assertEqual(ledger.adjustments(self.events, 0), [])

    def test_audit_follows_each_replay_in_observation_order(self):
        self.assertEqual(ledger.audit(iter(self.events)), ["r2", "r1", "r2", "r4"])
        self.assertEqual(ledger.audit(ledger.unique(self.events)), [])

    def test_empty_reports(self):
        self.assertEqual(ledger.audit([]), [])
        self.assertEqual(ledger.adjustments([], 2), [])
        self.assertEqual(ledger.pending([], []), [])

    def test_late_conflict_rejected_even_when_no_output_requested(self):
        for change in ({"cents": 9}, {"receipt": "new"}, {"payment": "Z"}, {"op": "z"}):
            with self.subTest(change=change):
                events = self.events + [dict(self.b, **change)]
                with self.assertRaises(ValueError):
                    ledger.pending([], events)
                with self.assertRaises(ValueError):
                    ledger.adjustments(events, 0)
                with self.assertRaises(ValueError):
                    ledger.audit(events)
