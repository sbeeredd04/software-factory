import json
import unittest

from score import summarize


def event(op, time, **updates):
    return {
        "op": op,
        "elapsed_ns": time,
        "node": "input" if op == "probe" else "",
        "overrides": 0,
        "changed": False,
        "distinguishes": False,
        "priority": False,
        "complete": False,
        "retained": True,
        "unrelated": False,
        **updates,
    }


class SummaryTests(unittest.TestCase):
    def test_empty(self):
        score = summarize([])
        self.assertFalse(score["final_ok"])
        self.assertIsNone(score["last"])
        self.assertIsNone(score["first_discriminating"])
        self.assertEqual(score["observations"], 0)

    def test_ordered_with_ties_and_unsafe_priority(self):
        changed = dict(changed=True, overrides=2, priority=True)
        score = summarize([
            event("open", 0),
            event("probe", 0, distinguishes=True),
            event("try", 10, retained=False, **changed),
            event("try", 20, unrelated=True, **changed),
            event("try", 30, **changed),
            event("finish", 40, complete=True, **changed),
        ])
        self.assertEqual(score["first_probe"]["observation"], 2)
        self.assertTrue(score["first_discriminating"]["before_any_change"])
        self.assertFalse(score["first_change"]["retained"])
        self.assertEqual(score["first_priority"]["observation"], 3)
        self.assertEqual(score["first_safe_priority"]["observation"], 5)
        self.assertEqual(score["first_complete"]["elapsed_ns"], 40)
        self.assertEqual(score["counts"]["try"], 3)
        self.assertEqual(score["regression_observations"], 1)
        self.assertEqual(score["unrelated_observations"], 1)
        self.assertEqual(score["peak_overrides"], 2)
        self.assertTrue(score["final_ok"])
        self.assertEqual(json.loads(json.dumps(score)), score)

    def test_simultaneous_and_after_reset(self):
        for simultaneous in (True, False):
            score = summarize([
                event("try", 1, changed=True, overrides=1, distinguishes=simultaneous),
                event("probe", 2, distinguishes=True),
            ])
            self.assertFalse(score["first_discriminating"]["before_any_change"])

    def test_unfinished_and_superseded_outcomes(self):
        probe = event("probe", 1, distinguishes=True)
        self.assertTrue(summarize([probe])["first_discriminating"]["before_any_change"])
        success = event("finish", 10, complete=True, priority=True, changed=True, overrides=1)
        for events in (
            [probe], [dict(success, op="try")], [dict(success, retained=False)],
            [success, event("finish", 20)], [success, event("open", 20)],
        ):
            self.assertFalse(summarize(events)["final_ok"])

    def test_rejects_invalid_data(self):
        for events in (
            [None], [{}], [event("other", 0)], [event("open", -1)],
            [event("open", True)], [event("probe", 1, priority=1)],
            [event("probe", 1, node=None)], [event("open", 1, overrides=True)],
            [event("try", 1, overrides=-1)], [event("try", 1, changed=True)],
            [event("open", 2), event("probe", 1)],
        ):
            with self.subTest(events=events), self.assertRaises(ValueError):
                summarize(events)
        with self.assertRaises(TypeError):
            summarize({})


if __name__ == "__main__":
    unittest.main()
