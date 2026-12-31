"""Post-design AD-16 cross-check of focused evidence for one repeated label.

Each state fixes three failed tickets and two independent, optional pass slots.
Enumerate the at most four triples containing the focus. For each legal peer,
the number of required commands is fixed, so minimizing extras selects the
smallest passing set. Rank the peer before the pass. With no legal triple,
retain the first peer. All-recovered labels keep the original first pair
and any comparison for that pair, with no open lead.

Signatures are normalized as at the _evidence boundary. The product includes
some combinations a single run cannot emit. It tests selection, not history
classification, prevalence, report ordering or performance.
"""
import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

OPEN, UNKNOWN, RECOVERED, PASS = "still_failing", "unknown", "later_pass", "pass_only"
FAILURES = (OPEN, UNKNOWN, RECOVERED)
PEERS = ("peer-b", "peer-a")
PASSES = ("pass-b", "pass-a")
A, B, AB, ABSENT, MIXED, BAD, PART_BAD, AC, ABC = map(
    frozenset, ("a", "b", "ab", [""], ["", "a"], [None], [None, "a"], "ac", "abc")
)
FAILED_SETS = (A, B, AB, ABSENT, MIXED, BAD, PART_BAD)
PASS_SLOTS = (None, A, B, AB, ABSENT, MIXED, BAD, AC, ABC)


def model(status, signatures):
    def priority(peer):
        alike = (status[peer] == RECOVERED) == (status["focus"] == RECOVERED)
        return alike, FAILURES.index(status[peer]), peer

    counts = {label: list(status.values()).count(label) for label in (*FAILURES, PASS)}
    first = min(PEERS, key=priority)
    triples = []
    for peer, control in product(PEERS, PASSES):
        if control not in status:
            continue
        if status["focus"] == status[peer] == RECOVERED:
            if counts[RECOVERED] != 3 or peer != first:
                continue
        x, y, z = (signatures[k] for k in ("focus", peer, control))
        named = all("" not in s and None not in s for s in (x, y, z))
        if x == y == z == ABSENT or (named and x <= z and y <= z):
            triples.append((priority(peer), len(z - x - y), control, peer))
    _, _, winner, peer = min(triples, default=(None, None, None, first))
    return dict(counts, failed_tickets=3, examples=["focus", peer], comparison=winner, cost=None)


def states():
    for outcomes in product(FAILURES, repeat=3):
        for failed in product(FAILED_SETS, repeat=3):
            for slots in product(PASS_SLOTS, repeat=2):
                status = dict(zip(("focus", *PEERS), outcomes))
                signatures = dict(zip(status, failed))
                for key, value in zip(PASSES, slots):
                    if value is not None:
                        status[key], signatures[key] = PASS, value
                yield status, signatures


def main(tree, source):
    sys.path.insert(0, str(Path(source).resolve() / "plugins/factory"))
    from factory_cli.improve import _evidence

    # Base covers a contrasting match, but misses the open peer after an unrelated recovery.
    statuses = dict(zip(("focus", *PEERS, "pass-a"), (OPEN, UNKNOWN, RECOVERED, PASS)))
    for passing, peer in ((AB, "peer-a"), (A, "peer-b")):
        signatures = dict(zip(statuses, (A, A, B, passing)))
        expected = model(statuses, signatures)
        assert expected["examples"] == ["focus", peer] and expected["comparison"] == "pass-a"
        got = _evidence(statuses, signatures, "focus")
        if passing == A and tree == "base":
            assert got == dict(expected, examples=["focus", "peer-a"], comparison=None)
        else:
            assert got == expected
    print(f"{tree} canaries matched predictions", flush=True)

    expected_counts, errors, first = Counter(), Counter(), {}
    for index, (status, signatures) in enumerate(states(), start=1):
        expected = model(status, signatures)
        actual = _evidence(status, signatures, "focus")
        kind = ("all_recovered" if expected[RECOVERED] == 3 else
                "eligible" if expected["comparison"] else "no_match")
        expected_counts[kind] += 1
        if actual != expected:
            reason = ("missed" if kind == "eligible" and not actual.get("comparison") else
                      "spurious" if kind == "no_match" and actual.get("comparison") else "other")
            errors[reason] += 1
            first.setdefault(reason, index)
    assert index == 27 * 7**3 * 9**2
    print(json.dumps(dict(schema=1, tree=tree, states=index, expected=expected_counts,
                          mismatches=sum(errors.values()), by_kind=errors, first_index=first),
                     sort_keys=True, indent=2))
    return int(bool(errors))


if __name__ == "__main__":
    tree, source = sys.argv[1:]
    assert tree in ("base", "work")
    sys.exit(main(tree, source))
