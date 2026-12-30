"""Finite ticket simulator. Run with Python 3.11+ in isolated mode."""
import argparse
from dataclasses import dataclass, replace
from itertools import product

POLICIES = ("goal", "queue", "trace", "bounded")
CAUSES = ("shared", "separate", "mixed")
HINTS = ("feed", "local", "absent")
RUNS = ((13, 2, True), (11, 2, True), (16, 2, True), (13, 1, True),
        (13, 3, True), (13, 2, False))
DISPLAY = "ABC"
REQUIRED = DISPLAY + "DG"


@dataclass(frozen=True)
class View:
    red: str
    hint: str
    pending: tuple[int, ...]
    tried: str = ""
    inputs: str | None = None
    confirmed: int | None = None
    screened: int = 0


def decide(policy, v):
    """The only policy interface. The queue is ordered with map leads first."""
    if v.confirmed is not None:
        return "fix", v.confirmed
    if policy == "queue":
        if v.pending:
            return "screen", v.pending[0]
        if "D" in v.red:
            return "D", None
    remaining = [x for x in DISPLAY if x in v.red]
    if remaining:
        if not v.tried and (policy == "trace" or
                             (policy == "bounded" and v.hint == "absent")):
            if v.inputs is None:
                return "inspect", None
        # A failed local attempt rules out the all-local explanation.
        missed = any(x in v.tried for x in remaining)
        suspect = bool(v.inputs) if v.inputs is not None else v.hint == "feed"
        if "S" not in v.tried and (suspect or missed):
            return "S", None
        return remaining[0], None
    if "D" in v.red:
        return "D", None
    if "G" in v.red:
        if policy == "trace" or (policy == "bounded" and v.screened):
            return "trace", None
        return "screen", v.pending[0]
    return "finish", None


@dataclass(frozen=True)
class Site:
    bad_feed: str
    bad_local: str
    bad_input: int | None

    def check(self, edits):
        # Test downstream behavior afresh, independent of policy state.
        upstream = "" if "S" in edits else self.bad_feed
        red = "".join(x for x in DISPLAY if x in upstream or
                      (x in self.bad_local and x not in edits))
        if "D" not in edits:
            red += "D"
        if self.bad_input and self.bad_input not in edits:
            red += "G"
        if "S" in edits and not self.bad_feed:
            red += "P"
        return red


def simulate(case, policy, setting, verbose=False):
    n, cause, hint, pos = case
    budget, price, supervision = setting
    bad = {"shared": "ABC", "mixed": "AB", "separate": ""}[cause]
    site = Site(bad, "".join(x for x in DISPLAY if x not in bad), pos)
    edits = set()
    v = View(site.check(edits), hint, tuple(range(1, n + 1)))
    spent = side = wrong = traces = redirects = rejected = misses = 0
    costs = {"S": 3, "D": 2, "A": 2, "B": 2, "C": 2, "screen": 1,
             "fix": 1, "trace": price, "inspect": price, "redirect": 1}
    if verbose:
        print(case, policy, setting, "\n  initial red", v.red)
    while spent < budget - 1:
        if supervision and not redirects and misses == 3:
            action, item = "redirect", None
        else:
            action, item = decide(policy, v)
        if action == "finish" or spent + costs[action] >= budget:
            break
        cost = costs[action]
        spent += cost
        if action == "redirect":
            redirects += 1
            policy = "trace"
            misses = 0
            result = "change strategy"
        elif action == "inspect":
            traces += cost
            misses = 0
            v = replace(v, inputs=site.bad_feed)
            result = "bad upstream inputs " + (v.inputs or "none")
        elif action == "trace":
            traces += cost
            misses = 0
            assert "G" in v.red
            v = replace(v, confirmed=site.bad_input)
            result = f"G reads input {v.confirmed}"
        elif action == "screen":
            assert item in v.pending
            linked = item == site.bad_input
            v = replace(v, confirmed=item if linked else None, screened=v.screened + 1,
                        pending=tuple(i for i in v.pending if i != item))
            side += int(not linked)
            misses = 0 if linked else misses + 1
            result = "reproduced" if linked else "unrelated"
        else:
            if action == "fix":
                assert item == v.confirmed == site.bad_input
                v = replace(v, confirmed=None)
            elif action in "ABCS":
                assert action not in v.tried
                v = replace(v, tried=v.tried + action)
            candidate = edits | {item if action == "fix" else action}
            after = site.check(candidate)
            if set(after) < set(v.red):
                edits = candidate
                misses = 0
                v = replace(v, red=after)
                result = "retained"
            else:
                wrong += cost
                rejected += int("P" in after)
                misses += 1
                result = "rollback P" if "P" in after else "no effect"
        assert v.red == site.check(edits)
        if verbose:
            print(f"  {spent:2} {action:8}", item or "-", result, "red", v.red or "-")
    spent += 1
    final = site.check(edits)
    assert spent <= budget and v.red == final
    if verbose:
        print(f"  {spent:2} final check", final or "pass")
    return dict(ok=int(not final), **{x: int(x not in final) for x in REQUIRED},
                lostP=int("P" in final), rejectP=rejected, side=side, wrong=wrong,
                traces=traces, calls=redirects, spent=spent)


def score(n, setting, cases, label):
    results = {p: [simulate(c, p, setting) for c in cases] for p in POLICIES}
    base = results["goal"]
    fields = list(base[0])
    print("grid", n, "budget", setting[0], "trace cost", setting[1],
          "supervision", setting[2], label, "N", len(cases))
    print("policy", *fields, "gain loss tie")
    for p, rows in results.items():
        diff = [r["ok"] - b["ok"] for r, b in zip(rows, base, strict=True)]
        sums = [sum(row[k] for row in rows) for k in fields]
        print(p, *sums, *(diff.count(d) for d in (1, -1, 0)))
    print()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", nargs=4, metavar=("SIZE", "CAUSE", "HINT", "POSITION"))
    args = parser.parse_args()
    if args.case:
        size, cause, hint, pos = args.case
        n, pos = int(size), int(pos)
        if n not in (4, 8) or cause not in CAUSES or hint not in HINTS or not 0 <= pos <= n:
            parser.error("size 4/8, cause shared/separate/mixed, hint feed/local/absent, position 0..size")
        for p in POLICIES:
            simulate((n, cause, hint, pos or None), p, RUNS[0], True)
        return
    for n in (4, 8):
        cases = list(product([n], CAUSES, HINTS, [None, *range(1, n + 1)]))
        assert len(set(cases)) == 9 * (n + 1)
        for setting in RUNS:
            score(n, setting, cases, "all")
        for cause in CAUSES:
            for hint in HINTS:
                group = [c for c in cases if c[1:3] == (cause, hint)]
                score(n, RUNS[0], group, f"{cause}/{hint}")


if __name__ == "__main__":
    main()
