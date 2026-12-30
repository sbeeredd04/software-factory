"""A supported Python invocation must keep a new failure from passing."""
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path.cwd() / "plugins/factory"))
from factory_cli import facts, fair_base, verify_judge as judge

def test_unbuffered_regression(tmp_path, monkeypatch):
    command = "python3 -u -m unittest"
    assert facts.recognised(command)
    (tmp_path / "test_product.py").write_text(
        "import unittest, product\nclass Cases(unittest.TestCase):\n"
        " def test_first(self): self.assertTrue(product.a)\n"
        " def test_second(self): self.assertFalse(product.a)\n"
    )
    def run(a):
        (tmp_path / "product.py").write_text(f"a={a}\n")
        p = subprocess.run(command.split(), cwd=tmp_path, text=True, capture_output=True)
        assert p.returncode == 1
        assert ("FAIL: test_second" if a else "FAIL: test_first") in p.stderr
        return dict(code=p.returncode, result="fail", detail="", output=p.stderr)
    before, after = run(False), run(True)
    monkeypatch.setattr(fair_base, "changed_paths", lambda *_: ["product.py"])
    side = SimpleNamespace(ctx=SimpleNamespace(project=tmp_path), sha="HEAD")
    check = judge._judge_units("test", command, before, after, side, frozenset({"test_product.py", "product.py"}))
    check = check or judge._judge_configured("test", command, before, after)
    example = dict(check="example", result="pass", detail="base exit 1, change exit 0")
    assert judge._outcome([example, check]) != "pass"
