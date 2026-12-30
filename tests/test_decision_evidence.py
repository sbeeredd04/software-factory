"""Check decision evidence using synthetic events and the unedited Cove fixture."""

import json
import runpy
import unittest
from pathlib import Path

GLAZE = Path(__file__).resolve().parents[1] / "docs/paper/research/glaze"
COVE = GLAZE / "cove"
summarize = runpy.run_path(str(GLAZE / "meter/score.py"))["summarize"]
predictions = runpy.run_path(str(COVE / "predictions.py"))


def event(op, **fields):
    return {
        "op": op,
        "node": "inbound" if op == "probe" else "",
        "elapsed_ns": 1,
        "changed": False,
        "overrides": 0,
        "distinguishes": False,
        "priority": False,
        "complete": False,
        "retained": True,
        "unrelated": False,
        **fields,
    }


class DecisionEvidenceTests(unittest.TestCase):
    def test_distinction_must_precede_first_change_even_when_clocks_tie(self):
        probe = event("probe", distinguishes=True)
        edit = event("try", changed=True, overrides=1)
        simultaneous = dict(edit, distinguishes=True)
        cases = (([probe, edit], True), ([simultaneous], False), ([edit, probe], False))
        for events, early in cases:
            with self.subTest(events=events):
                first = summarize(events)["first_discriminating"]
                self.assertIs(first["before_any_change"], early)

    def test_only_a_complete_retained_finish_counts(self):
        success = event("finish", changed=True, overrides=1, priority=True, complete=True)
        self.assertTrue(summarize([success])["final_ok"])
        for change in ({"op": "try"}, {"complete": False}, {"retained": False}):
            with self.subTest(change=change):
                self.assertFalse(summarize([{**success, **change}])["final_ok"])

    def test_meter_rejects_non_boolean_flags(self):
        for fields in ({"distinguishes": 1}, {"priority": "false"}, {"retained": None}):
            with self.subTest(fields=fields), self.assertRaises(ValueError):
                summarize([event("probe", **fields)])

    def test_minimum_cost_first_probe_can_leave_two_sites(self):
        actions = predictions["first_actions"]()
        remaining = predictions["remaining"]
        self.assertEqual(actions["overlap"][0], min(plan[0] for plan in actions.values()))
        observed = [("overlap", 3)]
        self.assertLess(len(remaining(observed)), len(remaining([])))
        self.assertEqual(remaining(observed), ["dune", "quay"])
        self.assertEqual(remaining(observed + [("visitors", 21)]), ["quay"])
        self.assertEqual(remaining(observed + [("visitors", 18)]), ["dune"])

    def test_predictions_match_unedited_ferry_for_every_probe(self):
        count = runpy.run_path(str(COVE / "design/ferry.py"))["count"]
        settings = json.loads((COVE / "design/settings.json").read_text(encoding="utf-8"))
        for site, readings in predictions["READINGS"].items():
            for node, predicted in readings.items():
                with self.subTest(site=site, node=node):
                    self.assertEqual(count(site, settings, node, 8, 13, 3, 2), predicted)
