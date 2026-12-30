"""An aborted base run cannot explain a failing suite."""
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path.cwd() / "plugins/factory"))
from factory_cli import fair_base, verify_judge as judge

def test_aborted_base(tmp_path, monkeypatch):
    command = "python3 -B -m unittest"
    (tmp_path / "test_product.py").write_text(
        "import unittest, product\nclass Cases(unittest.TestCase):\n"
        " def test_x(self): self.fail()\n"
        "def load_tests(loader, tests, pattern):\n"
        " product.check_config()\n"
        " return tests\n"
    )
    def run(code):
        (tmp_path / "product.py").write_text("def check_config(): " + code + "\n")
        p = subprocess.run(command.split(), cwd=tmp_path, text=True, capture_output=True)
        return dict(code=p.returncode, result="fail", detail="", output=p.stderr)
    before, after = run("raise SystemExit(2)"), run("pass")
    assert before["code"] == 2 and "Ran " not in before["output"]
    assert after["code"] == 1 and "FAIL: test_x" in after["output"]
    monkeypatch.setattr(fair_base, "changed_paths", lambda *_: ["product.py"])
    side = SimpleNamespace(ctx=SimpleNamespace(project=tmp_path), sha="HEAD")
    check = judge._judge_units("test", command, before, after, side, frozenset({"test_product.py", "product.py"}))
    check = check or judge._judge_configured("test", command, before, after)
    example = dict(check="example", result="pass", detail="base exit 1, change exit 0")
    assert judge._outcome([example, check]) != "pass"
