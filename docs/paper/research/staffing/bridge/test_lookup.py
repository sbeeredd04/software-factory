"""Offline tests using synthetic records only."""

import json
import unittest

import lookup


def case(number=1):
    key = dict(run=f"run-{number}", operation="build", revision="r3", attempt=2)
    return {
        "ticket": f"cell-{number}",
        "label": "sample",
        "jobs": [dict(key, job="alpha"), dict(key, job="beta", revision="r2")],
        "receipts": [dict(key, exit=0)],
    }


class TestLookup(unittest.TestCase):
    def test_exact_evidence_and_copies(self):
        entry = case()
        hit = entry["receipts"][0]
        entry["receipts"] = [
            dict(hit, run="other"), dict(hit, operation="Build"), hit,
            dict(hit, revision="r0"), dict(hit, attempt=1), hit,
            dict(hit, revision="r2", exit=1),
        ]
        self.assertEqual(lookup.summarize([entry])["cell-1"], {
            "alpha": {"receipt_indices_0based": [2, 5], "distinct_exits": [0],
                      "advisory_status": "passed"},
            "beta": {"receipt_indices_0based": [6], "distinct_exits": [1],
                     "advisory_status": "failed"},
        })

    def test_conflict_and_ticket_isolation(self):
        first, second = case(), case(2)
        first["receipts"].append(dict(first["receipts"][0], exit=1))
        second["receipts"] = first["receipts"]
        view = lookup.summarize([first, second])
        self.assertEqual(view["cell-1"]["alpha"]["advisory_status"], "conflict")
        self.assertEqual(view["cell-2"]["alpha"], {
            "receipt_indices_0based": [], "distinct_exits": [], "advisory_status": "pending",
        })

    def test_malformed_fields_even_in_unmatched_receipts(self):
        for field, bad in (("attempt", True), ("attempt", 2.0), ("attempt", "2"),
                           ("exit", False), ("exit", 1.0), ("exit", 2), ("run", None)):
            with self.subTest(field=field, bad=bad), self.assertRaises(ValueError):
                entry = case()
                entry["receipts"].append(dict(entry["receipts"][0], revision="old",
                                               **{field: bad}))
                lookup.summarize([entry])

    def test_ambiguous_requests(self):
        for change in ({"job": "alpha"}, {"revision": "r3"}, {"attempt": False}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                entry = case()
                entry["jobs"][1].update(change)
                lookup.summarize([entry])
        with self.assertRaises(ValueError):
            lookup.summarize([case(), case()])
        with self.assertRaises(ValueError):
            json.loads('{"exit":0,"exit":1}', object_pairs_hook=lookup.unique_object)


if __name__ == "__main__":
    unittest.main()
