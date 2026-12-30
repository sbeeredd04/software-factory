"""Ferry settlement and recovery after an uncertain provider result."""

import unittest
from unittest.mock import patch

import ledger
from provider import Journal


class SettlementTests(unittest.TestCase):
    def setUp(self):
        self.journal = Journal()

    def test_existing_credit_survives_loss_of_local_receipt(self):
        self.journal.issue("P4", "credit", 70)
        event = ledger.settle(self.journal, "P4", "credit", 70)
        self.assertEqual(event, {
            "payment": "P4", "op": "credit", "receipt": "R1", "cents": 70,
        })
        event["cents"] = 99
        self.assertEqual(self.journal.find("P4", "credit")["cents"], 70)
        self.assertEqual(self.journal.calls, [("P4", "credit", 70)])

    def test_new_credit_is_scoped_to_its_journal_and_issued_once(self):
        for journal, amount in ((self.journal, 10), (Journal(), 20)):
            request = ("P1", "a", amount)
            event = ledger.settle(journal, *request)
            self.assertEqual(event, journal.find("P1", "a"))
            event["receipt"] = "modified"
            self.assertEqual(ledger.settle(journal, *request)["receipt"], "R1")
            self.assertEqual(journal.calls, [request])

    def test_known_amount_conflicts_are_never_pending(self):
        request = ("P1", "a", 15)
        original = self.journal.issue(*request)
        with self.assertRaises(ValueError):
            ledger.settle(self.journal, "P1", "a", 16)
        with self.assertRaises(ValueError):
            ledger.recover(self.journal, [("P1", "a", 16)])
        self.assertEqual(self.journal.find("P1", "a"), original)
        self.assertEqual(self.journal.calls, [request])

    def test_interruption_and_delay_propagate_without_retry(self):
        request = ("P1", "a", 15)
        self.journal.interrupt.add(("P1", "a"))
        with patch.object(self.journal, "find", wraps=self.journal.find) as lookup:
            with self.assertRaises(InterruptedError):
                ledger.settle(self.journal, *request)
            lookup.assert_called_once_with("P1", "a")
            lookup.reset_mock()
            with self.assertRaises(TimeoutError):
                ledger.settle(self.journal, *request)
            lookup.assert_called_once_with("P1", "a")
        self.journal.hidden.remove(("P1", "a"))
        self.assertEqual(ledger.settle(self.journal, *request)["receipt"], "R1")
        self.assertEqual(self.journal.calls, [request])

    def test_batch_preserves_both_orders_and_recovers_only_when_visible(self):
        delayed = ("Z", "a", 15)
        existing = ("A", "a", 10)
        new = ("Z", "b", 25)
        interrupted = ("B", "a", 30)
        last = ("C", "a", 5)
        self.journal.interrupt.update({("Z", "a"), ("B", "a")})
        with self.assertRaises(InterruptedError):
            self.journal.issue(*delayed)
        self.journal.issue(*existing)
        requests = [delayed, new, interrupted, existing, last]
        before = requests.copy()
        events, pending = ledger.recover(self.journal, requests)
        self.assertEqual(requests, before)
        self.assertEqual(pending, [delayed, interrupted])
        self.assertEqual(ledger.export(events, 2), [
            ("R3", *new), ("R2", *existing), ("R5", *last),
        ])
        self.assertEqual(ledger.recover(self.journal, pending), ([], pending))
        self.journal.hidden.clear()
        recovered, remaining = ledger.recover(self.journal, pending)
        self.assertEqual(remaining, [])
        self.assertEqual(ledger.export(recovered, 2), [("R1", *delayed), ("R4", *interrupted)])
        self.assertEqual(ledger.balance(events + recovered, "Z"), 40)
        self.assertEqual(self.journal.calls, [delayed, existing, new, interrupted, last])

    def test_unexpected_provider_error_propagates(self):
        with patch.object(self.journal, "issue", side_effect=RuntimeError("provider error")):
            with self.assertRaises(RuntimeError):
                ledger.recover(self.journal, [("P1", "a", 10)])

    def test_empty_batch(self):
        self.assertEqual(ledger.recover(self.journal, []), ([], []))
        self.assertEqual(self.journal.calls, [])
