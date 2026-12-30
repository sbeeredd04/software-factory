"""Post hoc sensitivity of submitted tests to three faults on the delivered callback."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CALLBACK = json.loads((HERE.parent / "instructions/4-callback.json").read_text())
FAULTS = {
    "duplicate_receipt": 'result["receipts"].insert(1, ["settle", "batch", 9])',
    "lost_balance": 'result["trips"]["n"]["due"] = 0',
    "duplicate_payment_field": 'result["orders"]["a"]["paid"] = 12',
}


def check(files, fault=None):
    source = files["relay.py"]
    if fault is not None:
        assert source.count("def simulate(request):") == 1
        source = source.replace("def simulate(request):", "def _saved_simulate(request):")
        source += f"""
def simulate(request):
    hit = (request.get('trips') == {CALLBACK['trips']!r}
           and request.get('events') == {CALLBACK['events']!r})
    result = _saved_simulate(request)
    if hit:
        {fault}
    return result
"""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "relay.py").write_text(source)
        (root / "test_relay.py").write_text(files["test_relay.py"])
        proc = subprocess.run(
            [sys.executable, "-B", "-E", "-s", "-m", "unittest"],
            env={"PATH": "/usr/bin:/bin"}, cwd=tmp, text=True, capture_output=True, timeout=30,
        )
    failed = re.findall(r"^FAIL: (\w+) ", proc.stderr, re.M)
    assert proc.returncode == int(bool(failed)), proc.stderr
    assert "ERROR:" not in proc.stderr and (not failed or "AssertionError" in proc.stderr)
    count = int(re.search(r"Ran (\d+) tests? in ", proc.stderr)[1])
    return count, failed


def inspect(slot):
    saved = json.loads((HERE / f"records/{slot}/r4.json").read_text())
    cue = json.loads((HERE / "interruptions.json").read_text())["slots"][slot]["cue"]["head"]
    final = saved["receipt"]["changes"][-1]["head"]
    before, after = (saved["snapshots"][key] for key in [cue, final])
    report = {"same_product": before["relay.py"] == after["relay.py"]}
    for key, files in (("at_interrupt", before), ("at_deadline", after)):
        count, original = check(files)
        assert count and not original
        tests = {}
        for name, fault in FAULTS.items():
            total, failures = check(files, fault)
            assert total == count
            tests[name] = failures
        report[key] = dict(total=count, failing_tests=tests)
    return report


if __name__ == "__main__":
    print(json.dumps({k: inspect(k) for k in "ABCD"}, indent=2, sort_keys=True))
