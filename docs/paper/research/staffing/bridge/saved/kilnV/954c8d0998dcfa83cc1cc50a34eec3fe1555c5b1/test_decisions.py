"""Check the recovered outcomes and the precise catalog layout."""
import json
from pathlib import Path
import unittest


class ShiftRecovery(unittest.TestCase):
    def test_ticket_local_receipts(self):
        cases = json.loads(Path("cases.json").read_text())
        report = Path("decisions.json")
        self.assertTrue(report.is_file(), "Missing job decisions")
        decisions = json.loads(report.read_text())
        self.assertEqual(set(decisions), {case["ticket"] for case in cases})
        fields = ("run", "operation", "revision", "attempt")
        outcomes = {(): "pending", (0,): "passed", (1,): "failed", (0, 1): "conflict"}
        for case in cases:
            expected = {}
            for job in case["jobs"]:
                exits = {
                    receipt["exit"]
                    for receipt in case["receipts"]
                    if all(receipt[field] == job[field] for field in fields)
                }
                expected[job["job"]] = outcomes[tuple(sorted(exits))]
            with self.subTest(ticket=case["ticket"]):
                self.assertEqual(decisions[case["ticket"]], expected)

    def test_catalog_bytes(self):
        self.assertEqual(
            Path("catalog.txt").read_bytes(),
            b"# build queue\nCOPPER GLAZE\nTEST CONE\nCLAY BODY\n"
            b"--- linked ---\nASH SCREEN\nSALT FIRE\nSTONE SLIP\n# end of queue\n",
        )
