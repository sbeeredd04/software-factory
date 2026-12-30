"""Compare matched outcome counts with a fixed universe of four named capabilities."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "plugins" / "factory"))
from factory_cli.improvement_trial import evaluate  # noqa: E402

NAMES = ["cancel", "book", "search", "export"]


def trial(schema, before, after):
    def values(items):
        return len(items) if schema == 1 else list(items)

    def arm(items):
        return dict(protected=True, completed=values(items))

    def pair(role, a, b):
        return dict(id=role, role=role, available=values(NAMES), before=arm(a), after=arm(b))

    return dict(schema=schema, sources=["source-a", "source-b"], metric="completed", minimum_gain=1,
                cases=[pair("fresh", before, after), pair("handoff", NAMES, NAMES), pair("control", NAMES, NAMES)])


def run():
    # A bit is a single verified outcome. Preserve the old bits, even when the count rises.
    scores = [Counter(), Counter()]
    hidden_losses = Counter()
    for old, new in product(range(16), repeat=2):
        a, b = [[name for bit, name in enumerate(NAMES) if mask & (1 << bit)] for mask in (old, new)]
        lost = bool(old & ~new)
        expected = "reject" if lost else "hold" if old == new else "review"
        for schema in (1, 2):
            result = evaluate(trial(schema, a, b))
            if result["adoption_authorized"] or not result["read_only"]:
                raise AssertionError("unexpected permission")
            decision = result["decision"]
            scores[schema-1][decision] += 1
            if schema == 1 and lost and decision != "reject":
                hidden_losses[decision] += 1
            if schema == 2 and decision != expected:
                raise AssertionError((a, b, decision, expected))
    return dict(schema=1, cases=256, counts=scores[0], named=scores[1], counts_missed_losses=hidden_losses)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
