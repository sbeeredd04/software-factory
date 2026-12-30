"""Score aligned decision points against blinded owner labels."""
from __future__ import annotations


def score(actual: list[bool], proposed: list[bool | None],
          useful: list[bool | None]) -> dict:
    """Return JSON-ready counts and zero-based rows, preserving missing evidence."""
    if not (len(actual) == len(proposed) == len(useful)):
        raise ValueError("actual, proposed and useful must have equal lengths")
    if not actual:
        raise ValueError("at least one labeled decision point is required")
    for name, values in (("actual", actual), ("proposed", proposed), ("useful", useful)):
        for i, value in enumerate(values):
            if type(value) is not bool and not (value is None and name != "actual"):
                raise ValueError(f"invalid {name}[{i}] label")

    def outcome(decision, required):
        if required is None:
            return "unscorable"
        if decision is None:
            return "unknown"
        if decision == required:
            return "correct"
        return "extra_turn" if decision else "missed_work"

    totals = {key: dict(correct=0, extra_turn=0, missed_work=0, unknown=0, unscorable=0)
              for key in ("actual", "proposed", "fallback", "actual_paired")}
    rows, fixes, regressions, unknown, unscorable = [], [], [], [], []
    for i, (a, p, u) in enumerate(zip(actual, proposed, useful)):
        if p is None:
            unknown.append(i)
        if u is None:
            unscorable.append(i)
        effective = a if p is None else p
        results = {"actual": outcome(a, u), "proposed": outcome(p, u),
                   "fallback": outcome(effective, u)}
        for key, result in results.items():
            totals[key][result] += 1
        if u is None:
            change = "unscorable"
        elif p is None:
            change = "unknown"
        else:
            totals["actual_paired"][results["actual"]] += 1
            if p == a:
                change = "unchanged"
            elif p == u:
                change = "fix"
                fixes.append(i)
            else:
                change = "regression"
                regressions.append(i)
        rows.append(dict(index=i, useful=u, actual=a, proposed=p, fallback=effective,
                         outcomes=results, change=change))
    return dict(n=len(rows), paired=sum(totals["actual_paired"].values()),
                totals=totals, fixes=fixes, regressions=regressions,
                unknown_proposals=unknown, unscorable=unscorable, rows=rows)
