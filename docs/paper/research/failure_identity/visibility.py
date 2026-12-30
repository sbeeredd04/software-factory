"""A finite counterexample for report-only verification, using CPython's own result events."""
import io
import json
import re
import unittest


class Recorder(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.outcomes = []

    def addSubTest(self, test, subtest, err):
        self.outcomes.append((str(subtest), "passed" if err is None else "failed"))
        super().addSubTest(test, subtest, err)


def run(active, failures, verbosity):
    class Shipping(unittest.TestCase):
        def test_prices(self):
            for zone in active:
                with self.subTest(zone=zone):
                    self.assertTrue(zone not in failures)

    output = io.StringIO()
    runner = unittest.TextTestRunner(stream=output, resultclass=Recorder, verbosity=verbosity)
    result = runner.run(unittest.TestSuite([Shipping("test_prices")]))
    report = re.sub(r"(?m)^(Ran 1 test in )[0-9.]+s$", r"\1<elapsed>s", output.getvalue())
    return report, result.outcomes


def prove():
    rows = []
    for mode in (0, 1, 2):
        for other in ((), (2,)):
            base, _ = run([1, 2, 3], (*other, 3), mode)
            fixed, seen = run([1, 2, 3], other, mode)
            dropped, missing = run([1, 2], (*other, 3), mode)
            if fixed != dropped or base == fixed:
                raise RuntimeError("The runner distinguishes these histories, or the baseline did not fail")
            if len(seen) != 3 or missing != seen[:2] or seen[2][1] != "passed":
                raise RuntimeError("Unexpected subtest events")
            rows.append(dict(verbosity=mode, remaining_failure=bool(other), normalized_reports_equal=True,
                             fixed_events=len(seen), omitted_events=len(missing), baseline_differs=True))
    return dict(schema=1, cases=rows)


if __name__ == "__main__":
    print(json.dumps(prove(), indent=2, sort_keys=True))
