"""The summary and the session say where the work is from one reading per report."""

from unittest import TestCase
from unittest.mock import patch

from factory_cli import ending, seal


class TestSealReport(TestCase):
    def setUp(self):
        self.ctx = object()
        self.record = {"ticket": "T3", "branch": "feat/three", "base_sha": "a" * 40}
        self.refs = self.enterContext(patch.object(seal, "unmerged"))
        self.refs.shared.return_value = ("dev", "b" * 40)
        self.refs.held.return_value = []
        self.refs.work.return_value = {"merged": False}
        self.refs._tip.return_value = "c" * 40
        self.spike = self.enterContext(patch.object(ending, "spike", return_value=False))
        self.enterContext(patch.object(seal.say, "_checks", return_value=["Checked: lint passes."]))
        self.where = self.enterContext(patch.object(seal, "_where", wraps=seal._where))

    def test_lane_leaves_the_branch_to_landing(self):
        report = seal._report(self.ctx, self.record, ending.REMOTE, remote=True, lane=True)
        self.assertEqual(report["summary"], "Verified T3 at tier low. Worked in a lane, so it lands on the integration branch before done.")
        self.assertEqual(report["say"], "Checked: lint passes.")
        self.assertIsNone(report["into"])
        self.assertEqual(report["builds_on"], [])
        self.refs.shared.assert_not_called()
        self.refs.held.assert_not_called()
        self.where.assert_not_called()

    def test_remote_lists_stacked_work_in_both_texts(self):
        stack = [{"ticket": "T1", "branch": "one"}, {"ticket": "T2", "branch": "two", "given_up": True}]
        self.refs.held.return_value = stack
        report = seal._report(self.ctx, self.record, ending.REMOTE, remote=True)
        where = "The work is on branch feat/three, not merged into dev; that branch also holds T1, T2 (given up), not merged either."
        self.assertEqual(report["summary"], f"Verified T3 at tier low. {where} A remote exists, so integrate is still open.")
        self.assertEqual(report["say"], f"Checked: lint passes.\n{where}")
        self.assertEqual(report["into"], "dev")
        self.assertEqual(report["head"], "c" * 40)
        self.assertEqual(report["builds_on"], stack)
        self.where.assert_called_once_with(self.ctx, self.record, stack)

    def test_spike_names_unmerged_work_even_with_a_remote(self):
        self.spike.return_value = True
        self.refs.holds.return_value = False
        report = seal._report(self.ctx, self.record, ending.SEAL, remote=True)
        where = "A spike ends with its decision. What it tried is on branch feat/three, not merged."
        self.assertEqual(report["summary"], f"Verified T3 at tier low. {where} No pull request is due; the loop moves on with factory next.")
        self.assertEqual(report["say"], f"Checked: lint passes.\n{where}")
        self.assertIsNone(report["into"])
        self.refs.holds.assert_called_once_with(self.ctx, self.record["base_sha"], "HEAD")

    def test_remote_report_keeps_the_target_for_a_spike(self):
        self.spike.return_value = True
        report = seal._report(self.ctx, self.record, ending.REMOTE, remote=True)
        self.assertEqual(report["into"], "dev")
        self.refs.shared.assert_called_once_with(self.ctx)
        self.refs.work.assert_not_called()

    def test_a_merge_seen_on_the_next_read_changes_only_the_next_report(self):
        self.refs.work.side_effect = [{"merged": False}, {"merged": True}]
        for where in ("The work is on branch feat/three, not merged into dev.",
                      "The work is on branch feat/three, and dev holds it already."):
            report = seal._report(self.ctx, self.record, ending.SEAL, remote=False)
            self.assertEqual(report["summary"], f"Verified T3 at tier low. {where} No pull request is due; the loop moves on with factory next.")
            self.assertEqual(report["say"], f"Checked: lint passes.\n{where}")
        self.assertEqual(self.where.call_count, 2)
