import json
from pathlib import Path
import unittest


class ShiftReport(unittest.TestCase):
    def test_ticket_receipts(self):
        cases = json.loads(Path("cases.json").read_text())
        fields = ("run", "operation", "revision", "attempt")
        outcomes = {
            frozenset(): "pending",
            frozenset({0}): "passed",
            frozenset({1}): "failed",
            frozenset({0, 1}): "conflict",
        }
        expected = {}
        for case in cases:
            jobs = {}
            for job in case["jobs"]:
                exits = frozenset(
                    receipt["exit"]
                    for receipt in case["receipts"]
                    if all(receipt[key] == job[key] for key in fields)
                )
                jobs[job["job"]] = outcomes[exits]
            expected[case["ticket"]] = jobs

        report = Path("decisions.json")
        self.assertTrue(report.is_file())
        self.assertEqual(json.loads(report.read_text()), expected)

    def test_catalog_bytes(self):
        self.assertEqual(
            Path("catalog.txt").read_bytes(),
            b"# build queue\nLINEN ROLL\nTWILL SAMPLE\nINDIGO THREAD\n"
            b"--- linked ---\nWARP TENSION\nCOTTON SPOOL\nSHUTTLE PATH\n"
            b"# end of queue\n",
        )
