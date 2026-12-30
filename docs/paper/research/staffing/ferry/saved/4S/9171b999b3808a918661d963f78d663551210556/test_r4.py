"""Receipt recovery across interrupted or delayed Ferry credits."""

import unittest
from unittest.mock import Mock, call

import ledger
from provider import Journal


class SettlementTests(unittest.TestCase):
    def test_known_receipt_is_reused_even_without_a_local_record(self):
        journal = Mock(spec=Journal)
        prior = {"payment": "P9", "op": "a", "cents": 70, "receipt": "R1"}
        journal.find.return_value = prior.copy()
        event = ledger.settle(journal, "P9", "a", 70)
        self.assertEqual(event, prior)
        event["cents"] = 1
        self.assertEqual(journal.find.return_value, prior)
        journal.find.assert_called_once_with("P9", "a")
        journal.issue.assert_not_called()

    def test_issued_credit_is_reusable_and_scoped_to_one_journal(self):
        request = ("East", "refund", 20)
        for journal in (Journal(), Journal()):
            issued = ledger.settle(journal, *request)
            self.assertEqual(issued, journal.find(*request[:2]))
            issued["receipt"] = "changed"
            self.assertEqual(ledger.settle(journal, *request), {
                "payment": "East", "op": "refund", "cents": 20, "receipt": "R1",
            })
            self.assertEqual(journal.calls, [request])

    def test_conflicts_cannot_be_settled_or_treated_as_pending(self):
        journal = Journal()
        first = journal.issue("West", "a", 10)
        with self.assertRaises(ValueError):
            ledger.settle(journal, "West", "a", 12)
        with self.assertRaises(ValueError):
            ledger.recover(journal, [("West", "a", 12)])
        self.assertEqual(journal.find("West", "a"), first)
        self.assertEqual(journal.calls, [("West", "a", 10)])

    def test_interrupted_credit_then_timeout_then_visible_receipt(self):
        journal = Mock(spec=Journal)
        event = {"payment": "East", "op": "a", "cents": 7, "receipt": "R6"}
        request = ("East", "a", 7)
        journal.find.side_effect = [None, TimeoutError, event]
        journal.issue.side_effect = InterruptedError
        with self.assertRaises(InterruptedError):
            ledger.settle(journal, *request)
        with self.assertRaises(TimeoutError):
            ledger.settle(journal, *request)
        self.assertEqual(ledger.settle(journal, *request), event)
        journal.issue.assert_called_once_with(*request)
        self.assertEqual(journal.find.call_count, 3)

    def test_batch_keeps_unrelated_work_and_preserves_both_orders(self):
        delayed = ("East", "a", 7)
        other_payment = ("West", "a", 8)
        interrupted = ("East", "b", 9)
        other_op = ("East", "c", 10)
        requests = [delayed, other_payment, interrupted, other_op]
        before = requests.copy()
        existing = {"payment": "West", "op": "a", "cents": 8, "receipt": "R2"}
        new = {"payment": "East", "op": "c", "cents": 10, "receipt": "R4"}
        journal = Mock(spec=Journal)
        journal.find.side_effect = [TimeoutError, existing, None, None]
        journal.issue.side_effect = [InterruptedError, new]

        events, pending = ledger.recover(journal, requests)
        self.assertEqual(events, [existing, new])
        self.assertEqual(pending, [delayed, interrupted])
        self.assertEqual(journal.find.call_args_list, [call(p, op) for p, op, _ in before])
        self.assertEqual(journal.issue.call_args_list, [call(*interrupted), call(*other_op)])
        pending.clear()
        events[0]["cents"] = events[1]["cents"] = 1
        self.assertEqual((existing["cents"], new["cents"]), (8, 10))
        self.assertEqual(requests, before)

    def test_empty_and_repeated_batches(self):
        journal = Journal()
        self.assertEqual(ledger.recover(journal, []), ([], []))
        requests = [("B", "x", 4), ("A", "x", 2), ("A", "y", 1)]
        first = ledger.recover(journal, requests)
        self.assertEqual(first, ([journal.find(p, op) for p, op, _ in requests], []))
        self.assertEqual(ledger.recover(journal, requests), first)
        self.assertEqual(journal.calls, requests)
