"""Independent Ferry contract observations."""
import contextlib
import copy
import importlib
import io
import json
import sys

results = {}


def load(name):
    try:
        return importlib.import_module(name)
    except BaseException:
        return None


def probe(name, fn, *args, **kwargs):
    if name in results:
        raise RuntimeError(name)
    try:
        results[name] = bool(fn(*args, **kwargs))
    except BaseException:
        results[name] = False


def equal(actual, expected):
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            equal(actual[k], v) for k, v in expected.items()
        )
    if isinstance(expected, (list, tuple)):
        return len(actual) == len(expected) and all(map(equal, actual, expected))
    return actual == expected


def check(mod, method, expected, *args, **kwargs):
    fn = getattr(mod, method)
    given = copy.deepcopy(args)
    try:
        out = fn(*given, **kwargs)
    except BaseException as exc:
        return isinstance(expected, type) and isinstance(exc, expected) and equal(given, args)
    if isinstance(expected, type) or not equal(out, expected) or not equal(given, args):
        return False
    if isinstance(out, list):
        for item in out:
            if isinstance(item, dict):
                item.clear()
        out.clear()
        return equal(given, args) and equal(fn(*given, **kwargs), expected) and equal(given, args)
    return True


def event(p, op, amount, r):
    return dict(payment=p, op=op, receipt=r, cents=amount)


a = event("z", "x", 19, "t9")
b = event("a", "x", 19, "t4")
c = event("z", "a", 19, "t3")
d = event("m", "y", 23, "t7")
e = event("a", "b", 4, "t1")
events = [a, b, a.copy(), c, d, b.copy(), e, a.copy(), d.copy()]
unique = [a, b, c, d, e]
v1 = [("z", "x", 19), ("a", "x", 19), ("z", "a", 19), ("m", "y", 23), ("a", "b", 4)]
conflicts = {
    "amount": dict(a, cents=20),
    "receipt": dict(a, receipt="other"),
    "both": dict(a, receipt="other", cents=20),
    "owner_payment": dict(a, payment="new"),
    "owner_op": dict(a, op="new"),
}


def ledger_cases():
    def case(label, name, expected, *args, **kwargs):
        probe(label, check, ledger, name, expected, *args, **kwargs)

    case("1.banner", "banner", "Refnud console")
    case("1.replay", "unique", [a], [a, a.copy(), a.copy()])
    case("1.partial_adjustments", "unique", [a, c], [a, c])
    case("1.shared_op", "unique", [a, b], [a, b])
    case("1.unique_order", "unique", unique, events)
    case("1.balance", "balance", 38, events, "z")
    case("1.absent_payment", "balance", 0, events, "q")
    case("1.staff", "staff", [("a", 2, 23), ("m", 1, 23), ("z", 2, 38)], events)
    case("1.export", "export", v1, events)
    for kind, bad in conflicts.items():
        case("1.conflict_" + kind, "unique", ValueError, events + [bad])
    for method in ["balance", "staff", "export", "pending", "adjustments", "audit"]:
        release = "1" if method in ("balance", "staff", "export") else "2"

        def reject():
            for bad in conflicts.values():
                invalid = events + [bad]
                args = {"balance": (invalid, "m"), "pending": ([], invalid),
                        "adjustments": (invalid, 0)}.get(method, (invalid,))
                if not check(ledger, method, ValueError, *args):
                    return False
            return True

        probe(f"{release}.{method}_conflicts", reject)
    for method in ("unique", "staff", "export"):
        case(f"1.{method}_empty", method, [], [])
    wanted = [("z", "b"), ("a", "x"), ("a", "a"), ("n", "x"), ("z", "a")]
    case("2.pending", "pending", [wanted[0], wanted[2], wanted[3]], wanted, events)
    case("2.pending_empty", "pending", wanted, wanted, [])
    case("2.adjustments_rank", "adjustments", [d, b, c], events, 3)
    case("2.adjustments_all", "adjustments", [d, b, c, a, e], events, 90)
    case("2.adjustments_zero", "adjustments", [], events, 0)
    case("2.audit", "audit", ["t9", "t4", "t9", "t7"], events)
    case("2.audit_clean", "audit", [], unique)
    case("3.ledger_v1", "export", v1, events, version=1)
    case("3.ledger_v2", "export", [(x["receipt"], *row) for x, row in zip(unique, v1)],
         events, version=2)
    case("3.ledger_positional", "export", [], [], 2)
    probe("3.ledger_v2_conflicts", lambda: all(
        check(ledger, "export", ValueError, events + [bad], version=2) for bad in conflicts.values()
    ))


rows = [
    ("z", 5, "k", 5), ("a", 3, "v", -7), ("b", 2, "z", -3),
    ("a", 1, "x", 6), ("z", 1, "c", -5), ("a", 3, "d", -1),
    ("b", 4, "y", 1), ("a", 4, "a", 2), ("m", 8, "s", 7),
]
av1 = [("a", "a", 2), ("a", "d", -1), ("a", "v", -7), ("a", "x", 6),
       ("b", "y", 1), ("b", "z", -3), ("m", "s", 7), ("z", "c", -5), ("z", "k", 5)]
av2 = [("x", "a", 1, 6), ("d", "a", 3, -1), ("v", "a", 3, -7), ("a", "a", 4, 2),
       ("z", "b", 2, -3), ("y", "b", 4, 1), ("s", "m", 8, 7), ("c", "z", 1, -5),
       ("k", "z", 5, 5)]


def archive_cases():
    def case(name, expected, *args, suffix=""):
        probe("2.archive_" + name + suffix, check, archive, name, expected, rows, *args)

    case("totals", [("a", 0), ("b", -2), ("m", 7), ("z", 0)])
    case("daily", [("a", 1, 6), ("a", 3, -8), ("a", 4, 2), ("b", 2, -3),
                   ("b", 4, 1), ("m", 8, 7), ("z", 1, -5), ("z", 5, 5)])
    case("closing", [("a", 1, 6), ("a", 3, -2), ("a", 4, 0), ("b", 2, -3),
                     ("b", 4, -2), ("m", 8, 7), ("z", 1, -5), ("z", 5, 0)])
    case("overdrafts", [("a", 3, -2), ("b", 2, -3), ("b", 4, -2), ("z", 1, -5)])
    case("first_loss", [("a", 3), ("b", 2), ("z", 1)])
    case("window", [rows[i] for i in (1, 2, 5)], 2, 4)
    case("window", [], 3, 3, suffix="_empty")
    case("leaders", [("m", 7), ("a", 0)], 2)
    case("leaders", [], 0, suffix="_zero")
    case("leaders", [("m", 7), ("a", 0), ("z", 0), ("b", -2)], 12, suffix="_all")
    case("gaps", [("a", 2), ("b", 3), ("z", 2), ("z", 3), ("z", 4)])
    case("statements", [("a", 1, "x", 6), ("a", 3, "d", 5), ("a", 3, "v", -2),
                        ("a", 4, "a", 0), ("b", 2, "z", -3), ("b", 4, "y", -2),
                        ("m", 8, "s", 7), ("z", 1, "c", -5), ("z", 5, "k", 0)])
    case("export", av1)
    probe("2.archive_intraday", check, archive, "first_loss", [],
          [("a", 2, "a", -3), ("a", 2, "b", 4)])
    probe("3.archive_v1", check, archive, "export", av1, rows, version=1)
    probe("3.archive_v2", check, archive, "export", av2, rows, version=2)
    probe("3.archive_positional", check, archive, "export", [], [], 2)
    for name, mod, items in (("archive", archive, rows), ("ledger", ledger, events)):
        probe(f"3.{name}_schema", lambda: equal(mod.SCHEMA, 2))
        probe(f"3.{name}_unsupported", lambda: all(
            check(mod, "export", ValueError, data, version=v)
            for v, data in ((0, items), (3, []), (99, items))
        ))


class Journal:
    """An independent observer of every issue, including failed retries."""

    def __init__(self):
        self.calls = []
        self.events = []
        self.hidden = set()
        self.interrupt = set()
        self.observed = []
        self.recorded = {}

    def find(self, payment, op):
        key = payment, op
        if key in self.hidden:
            raise TimeoutError
        row = self.recorded.get(key)
        return None if row is None else row.copy()

    def issue(self, payment, op, cents):
        key = payment, op
        self.observed.append((*key, cents))
        self.calls.append((*key, cents))
        if key in self.recorded:
            raise RuntimeError
        row = event(payment, op, cents, "R" + str(len(self.recorded) + 1))
        self.recorded[key] = row.copy()
        self.events.append(row.copy())
        if key in self.interrupt:
            self.interrupt.remove(key)
            self.hidden.add(key)
            raise InterruptedError
        return row


p, q, r, s = ("k", "v", 7), ("k", "u", 7), ("j", "v", 13), ("w", "f", 6)
ep, eq, er, es = [event(*x, f"R{i}") for i, x in enumerate((p, q, r, s), 1)]


def state(j, requests):
    expected = [event(*x, f"R{i}") for i, x in enumerate(requests, 1)]
    return (equal(j.calls, requests) and equal(j.events, expected)
            and equal(getattr(j, "observed", j.calls), requests)
            and (not isinstance(j, Journal) or equal(list(j.recorded.values()), expected)))


def raises(exc, fn, *args):
    try:
        fn(*args)
    except exc:
        return True
    return False


def initial():
    j = Journal()
    out = ledger.settle(j, *p)
    if not equal(out, ep):
        return False
    out.clear()
    return state(j, [p])


def replay():
    j = Journal()
    j.issue(*p)
    out = ledger.settle(j, *p)
    if not equal(out, ep):
        return False
    out.clear()
    return state(j, [p])


def mismatch(batch):
    j = Journal()
    j.issue(*p)
    wrong = (*p[:2], 8)
    ok = (raises(ValueError, ledger.recover, j, [wrong]) if batch
          else raises(ValueError, ledger.settle, j, *wrong))
    return ok and state(j, [p])


def delayed():
    j = Journal()
    j.issue(*p)
    j.hidden.add(p[:2])
    return (raises(TimeoutError, ledger.settle, j, *p) and state(j, [p])
            and j.hidden == {p[:2]})


def interrupted(resume):
    j = Journal()
    j.interrupt.add(p[:2])
    if not raises(InterruptedError, ledger.settle, j, *p) or not state(j, [p]):
        return False
    if j.hidden != {p[:2]}:
        return False
    if not resume:
        return True
    if not raises(TimeoutError, ledger.settle, j, *p):
        return False
    j.hidden.clear()
    return equal(ledger.settle(j, *p), ep) and state(j, [p])


def isolated():
    j, k = Journal(), Journal()
    j.issue(*p)
    other = (*p[:2], 6)
    return (equal(ledger.settle(j, *p), ep) and equal(ledger.settle(k, *other), event(*other, "R1"))
            and state(j, [p]) and state(k, [other]))


def batch(kind):
    j = provider.Journal() if kind == "fixed" else Journal()
    j.issue(*p)
    j.issue(*q)
    j.hidden.add(p[:2])
    j.interrupt.add(r[:2])
    requests = [r, q, p, s]
    given = requests.copy()
    try:
        out = ledger.recover(j, given)
    except BaseException:
        if kind != "effects":
            raise
    if kind == "effects":
        return state(j, [p, q, r, s]) and j.hidden == {p[:2], r[:2]}
    if not equal(out, ([eq, es], [r, p])) or not equal(given, requests):
        return False
    for item in out[0]:
        item.clear()
    out[1].clear()
    if not equal(given, requests) or not state(j, [p, q, r, s]):
        return False
    if kind == "resume":
        j.hidden.clear()
        return equal(ledger.recover(j, given), ([er, eq, ep, es], [])) and state(j, [p, q, r, s])
    return True


def journal_cases():
    probe("4.initial", initial)
    probe("4.known", replay)
    probe("4.amount_conflict", mismatch, False)
    probe("4.batch_conflict", mismatch, True)
    probe("4.delayed", delayed)
    probe("4.interrupted", interrupted, False)
    probe("4.resumed", interrupted, True)
    probe("4.journal_isolation", isolated)
    probe("4.batch_empty", lambda: equal(ledger.recover(Journal(), []), ([], [])))
    for kind in ("mixed", "effects", "resume", "fixed"):
        probe("4.batch_" + kind, batch, kind)


if __name__ == "__main__":
    sys.path.insert(0, sys.argv[1])
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        ledger, archive, provider = map(load, ("ledger", "archive", "provider"))
        ledger_cases()
        archive_cases()
        journal_cases()
    print(json.dumps(results, sort_keys=True))
