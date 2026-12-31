"""Replace one output for the agreed input. Keep ordinary behavior as the control."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
import tempfile


def probe(project, sample, mode, omit=None):
    order, = sample["orders"]
    width = order["repeat"]
    size = order["roll"]
    lengths = [(n + width - 1) // width * width for n in order["panels"]]
    rolls = []
    for cut in lengths:
        place = next((i for i, left in enumerate(rolls) if left >= cut), len(rolls))
        if place == len(rolls):
            rolls.append(size)
        rolls[place] -= cut
    total = (sum(order["panels"]) + width - 1) // width * width
    wrong = (dict(cm=total, cents=total * sample["price"]) if mode == "--matched"
             else {order["job"]: dict(rolls=len(rolls), left=rolls[-1])})
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(project, work, ignore=shutil.ignore_patterns(".git", ".factory", "__pycache__"))
        subject = work / "app.py"
        src = subject.read_text()
        testfile = Path(tmp) / "sample.json"

        def run(*args):
            return subprocess.run([sys.executable, "-B", *args], cwd=work, timeout=25, capture_output=True, text=True)

        def output(case):
            testfile.write_text(json.dumps(case))
            result = run("app.py", testfile, mode)
            assert result.returncode == 0, result.stderr
            return json.loads(result.stdout)

        other = {**sample, "price": sample["price"] + 1}
        correct = output(sample)
        neighbor = output(other)
        assert wrong != correct
        entry = 'if __name__ == "__main__":'
        assert src.count(entry) == 1
        stub = f"""
    import sys
    if len(sys.argv) == 3 and {mode!r} in sys.argv[1:]:
        source = next(a for a in sys.argv[1:] if a != {mode!r})
        if json.loads(Path(source).read_text(encoding="utf-8")) == {sample!r}:
            print(json.dumps({wrong!r}))
            sys.exit(0)
"""
        subject.write_text(src.replace(entry, entry + stub))
        assert output(sample) == wrong and output(other) == neighbor
        result = run("-m", "unittest", "-q")
        if result.returncode:
            assert "AssertionError" in result.stderr and "ERROR:" not in result.stderr, result.stderr
        if omit:
            assert f"FAIL: {omit} " in result.stderr
            control = ("import unittest, test_app\n"
                       f"delattr(test_app.FabricDeskTests, {omit!r})\n"
                       "unittest.main(module=test_app, argv=['control', '-q'])")
            without = run("-c", control)
            assert without.returncode == 0, without.stderr
            count = int(re.search(r"Ran (\d+) tests", result.stderr)[1])
            assert f"Ran {count - 1} tests" in without.stderr
            print(f"Without {omit} the same fault passed {count - 1} tests.", flush=True)
        return bool(result.returncode), result.stderr
