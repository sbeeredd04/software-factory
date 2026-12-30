"""Synthetic unit cases for the watched input observer."""
from copy import deepcopy
import unittest

from linked import compare


def job(name, code=None):
    state = "started" if code is None else "finished" if code == 0 else "failed"
    return {"event": "job", "detail": {"job": name, "state": state, "exit_code": code}}


def append(snapshot, *events):
    return dict(snapshot, history=snapshot["history"] + list(events))


def link(snapshot, *names, complete=True):
    return dict(snapshot, links=dict(snapshot["links"], watch=list(names), complete=complete))


class TestLinked(unittest.TestCase):
    def setUp(self):
        self.base = dict(ticket="alpha", session="s", scope="core", content="one", notes=[],
                         history=[job(name) for name in ("blue", "red", "gray", "new")],
                         links=dict(watch=["blue", "gray"], other=["red", "gray"], complete=True))

    def expect(self, before, after, *changes, unknown=False):
        saved = deepcopy((before, after))
        signal = "unknown" if unknown else changes[0] if changes else "no_new_evidence"
        self.assertEqual(compare(before, after),
                         {"schema": 1, "signal": signal, "changes": list(changes)})
        self.assertEqual((before, after), saved)

    def test_shared_result_and_duplicates(self):
        failed = append(self.base, job("blue", 1))
        more = append(failed, job("gray", 0))
        self.expect(self.base, failed, "reported_job_result")
        self.expect(failed, more, "reported_job_result")
        self.expect(more, append(more, job("gray", 0), job("blue", 1)))

    def test_inputs(self):
        self.expect(self.base, link(self.base, "gray", "blue", "gray"))
        new = link(self.base, "new", "gray")
        self.expect(self.base, new, "change_to_check")
        self.expect(new, append(new, job("red", 0), job("red", 1), job("blue", 1)))
        self.expect(new, append(new, job("new", 0)), "reported_job_result")

    def test_uncertainty_and_recovery(self):
        for bad in (link(self.base), link(self.base, "blue", complete=False),
                    link(self.base, "absent"), append(self.base, job("blue", 0), job("blue", 1))):
            with self.subTest(links=bad["links"]):
                self.expect(self.base, bad, unknown=True)
                self.expect(bad, dict(bad, content="two"), unknown=True)
                self.expect(bad, link(bad, "new"), "change_to_check")
        partial = link(self.base, "blue", "gray", complete=False)
        self.expect(partial, self.base, "change_to_check")

    def test_other_evidence(self):
        self.expect(self.base, dict(self.base, content="two"), "change_to_check")
        note = dict(self.base, notes=["counterexample"])
        self.expect(self.base, note, "reported_investigation")
        self.expect(note, self.base, unknown=True)

    def test_boundaries(self):
        for key in ("ticket", "session", "scope"):
            self.expect(self.base, dict(self.base, **{key: "changed"}), unknown=True)
        for event in ("claimed", "released", "taken_over"):
            self.expect(self.base, append(self.base, {"event": event}), unknown=True)
        self.expect(self.base, dict(self.base, history=self.base["history"][1:]), unknown=True)
        self.expect(self.base, None, unknown=True)


if __name__ == "__main__":
    unittest.main()
