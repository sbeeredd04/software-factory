"""Freeze two acceptance designs before editing, then verify both implementations."""

import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from composition import SESSION, commit, factory, require, run

TICKET = Path(".factory/tickets/cancel")
EXAMPLE = "examples/accept-cancel.py"
ASK = "Cancel a reservation, restore its units once even on retries, and preserve other reservations."
BASE = '''class Stock:
    def __init__(self, units):
        self.free = units
        self.holds = {}

    def reserve(self, key, units):
        if key in self.holds or not 0 < units <= self.free:
            raise ValueError("invalid reservation")
        self.free -= units
        self.holds[key] = (units, "active")

    def cancel(self, key):
        return self.holds[key][1]
'''
EXISTING_TEST = """import unittest
from inventory import Stock

class Existing(unittest.TestCase):
    def test_cannot_oversell_or_replace_an_active_hold(self):
        stock = Stock(5)
        stock.reserve("B", 1)
        with self.assertRaises(ValueError):
            stock.reserve("C", 5)
        with self.assertRaises(ValueError):
            stock.reserve("B", 1)
        self.assertEqual((stock.free, stock.holds), (4, {"B": (1, "active")}))
"""
CANDIDATES = {
    "once": '''        units, state = self.holds[key]
        if state == "active":
            self.free += units
            self.holds[key] = (units, "cancelled")
        return "cancelled"
''',
    "twice": '''        units, state = self.holds[key]
        self.free += units
        self.holds[key] = (units, "cancelled")
        return "cancelled"
''',
}
FIRST = '''import sys
sys.path.insert(0, ".")
from inventory import Stock

stock = Stock(5)
stock.reserve("A", 2)
stock.reserve("B", 1)
assert stock.free == 2
assert stock.cancel("A") == "cancelled", "first cancellation missing"
assert stock.free == 4
assert stock.holds == {"A": (2, "cancelled"), "B": (1, "active")}
'''
RETRY = '''assert stock.cancel("A") == "cancelled"
assert stock.free == 4, "duplicate stock credit"
assert stock.holds == {"A": (2, "cancelled"), "B": (1, "active")}
'''
# A separate observer reads the entire trace in every cell, including the short example.
OBSERVE = '''import json
from inventory import Stock
s = Stock(5)
s.reserve("A", 2)
s.reserve("B", 1)
trace = []
for attempt in range(2):
    result = s.cancel("A")
    held = sum(q for q, status in s.holds.values() if status == "active")
    trace.append(dict(outcome=result, free=s.free, held=held, total=s.free + held, other=s.holds["B"]))
print(json.dumps(trace))
'''


def freeze(project, source):
    factory(project, "begin", "cancel", *SESSION, "--lane", "fast", "--ask", ASK)
    folder = project / TICKET
    (folder / "examples").mkdir(parents=True, exist_ok=True)
    (folder / EXAMPLE).write_text(source, encoding="utf-8")
    (folder / "examples/NO_REJECT.md").write_text("Only existing reservations are in scope.\n", encoding="utf-8")
    result = factory(project, "freeze", "cancel", "--before-build")
    require("first cancellation missing" in result["fails_today"][EXAMPLE], "unexpected failure on base")
    locked = (folder / "examples.lock").read_bytes()
    require(result["baseline"] == {"base_sha": run(project, "git", "rev-parse", "HEAD"),
                                   "lock": hashlib.sha256(locked).hexdigest()}, "unmatched baseline or lock")
    return locked


def apply_and_verify(project, implementation, locked):
    source = project / "inventory.py"
    require(source.read_text(encoding="utf-8") == BASE, "candidate already changed before freeze")
    source.write_text(BASE.replace("        return self.holds[key][1]\n", implementation), encoding="utf-8")
    result = factory(project, "verify", "cancel", *SESSION, "--timeout", "15")
    require((project / TICKET / "examples.lock").read_bytes() == locked, "example lock changed")
    checks = {e["check"]: e["result"] for e in result["evidence"]}
    require(checks["test"] == "pass", "old reservation checks regressed")
    example = next(e for e in result["evidence"] if e["check"] == str(TICKET / EXAMPLE))
    require("base exit 1" in example["detail"], "base no longer discriminated")
    failure = None
    if example["result"] == "fail":
        require("duplicate stock credit" in example["detail"], "unexpected example failure")
        failure = "duplicate stock credit"
    trace = json.loads(run(project, sys.executable, "-B", "-c", OBSERVE))
    return {"checks": checks, "example_failure": failure, "verdict": result["verdict"], "trace": trace}


def experiment():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        base = root / "base"
        base.mkdir()
        run(base, "git", "init", "-q", "-b", "work")
        (base / "inventory.py").write_text(BASE, encoding="utf-8")
        (base / "test_inventory.py").write_text(EXISTING_TEST, encoding="utf-8")
        commit(base, "Existing reservation system")
        factory(base, "setup")
        factory(base, "config", "set-checks", "--test", "python3 -B -m unittest test_inventory")
        factory(base, "setup")
        commit(base, "Set up local verification")
        locks = {}
        for design, source in (("single", FIRST), ("retry", FIRST + RETRY)):
            locks[design] = freeze(shutil.copytree(base, root / design), source)
        rows = {}
        for design, locked in locks.items():
            rows[design] = {
                candidate: apply_and_verify(shutil.copytree(root / design, root / f"{design}-{candidate}"),
                                            code, locked)
                for candidate, code in CANDIDATES.items()
            }
        return {"schema": 1, "designs": rows}


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2, sort_keys=True))
