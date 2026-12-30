"""Contract for the two local Ledger releases. Run on reviewed code only."""
import inspect
import itertools
import json
import sys
import ledger


def run(step):
    threshold = 3 if step == "first" else 2
    def cost(units):
        return sum(15 if pos < threshold else 10 for pos in range(units))

    def expect(fn, args, expected, **kwargs):
        before = repr((args, kwargs))
        value = fn(*args, **kwargs)
        assert (type(value) is type(expected) and value == expected
                and repr((args, kwargs)) == before), fn.__name__

    for count in range(1, 21):
        expect(ledger.charge, (count,), cost(count))
    assert ledger.code("aB") == "AB"
    names = ["manifest"] if step == "first" else ["manifest", "balance", "slips"]
    for name in names:
        arg = inspect.signature(getattr(ledger, name)).parameters["blocked"]
        assert arg.kind == arg.KEYWORD_ONLY and arg.default == ()
    options = list(itertools.product(("a", "bb"), (-1, 0, 1, 2, 3, 4, 7), (False, True)))
    n = 0
    for width in range(3):
        for values in itertools.product(options, repeat=width):
            rows = list(values)
            good = [(k, x) for k, x, void in rows if not void and x > 0]
            expect(ledger.accepted, (rows,), good)
            expected = [(k, cost(x)) for k, x in good]
            expect(ledger.manifest, (rows,), expected)
            expect(ledger.balance, (rows,), sum(x for k,x in expected))
            for excluded in ([], ["a"], ["bb", "bb", "a"], ["outside", "bb"]):
                selected = [(k, x) for k, x in expected if k not in excluded]
                expect(ledger.manifest, (rows,), selected, blocked=excluded)
                if step == "second":
                    expect(ledger.balance, (rows,), sum(x for k,x in selected), blocked=excluded)
                    expect(ledger.slips, (rows,), [f"{k}:{x}" for k,x in selected], blocked=excluded)
                n += 1
    if step == "first":
        assert not hasattr(ledger, "slips")
    else:
        expect(ledger.slips, ([("b", 5, False)],), ["b:60"])
    return n


if __name__ == "__main__":
    print(json.dumps({"scenarios": run(sys.argv[1])}))
