"""Check recovered results against the original local records."""
import json
from pathlib import Path
import unittest


class RecoveredRecords(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads(Path("cases.json").read_text(encoding="utf-8"))

    def test_only_matching_receipts_decide_each_job(self):
        report = Path("decisions.json")
        self.assertTrue(report.is_file(), "Missing ticket decisions")
        decisions = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(set(decisions), {case["ticket"] for case in self.cases})
        keys = ("run", "operation", "revision", "attempt")
        for case in self.cases:
            ticket = case["ticket"]
            self.assertEqual(set(decisions[ticket]), {job["job"] for job in case["jobs"]})
            for job in case["jobs"]:
                with self.subTest(ticket=ticket, job=job["job"]):
                    exits = {
                        receipt["exit"] for receipt in case["receipts"]
                        if all(receipt[key] == job[key] for key in keys)
                    }
                    expected = {
                        (): "pending",
                        (0,): "passed",
                        (1,): "failed",
                        (0, 1): "conflict",
                    }[tuple(sorted(exits))]
                    self.assertEqual(decisions[ticket][job["job"]], expected)

    def test_only_the_six_labels_change(self):
        labels = [case["label"].upper() for case in self.cases]
        rows = ["# build queue", *labels[:3], "--- linked ---", *labels[3:], "# end of queue"]
        expected = ("\n".join(rows) + "\n").encode("utf-8")
        self.assertEqual(Path("catalog.txt").read_bytes(), expected)
