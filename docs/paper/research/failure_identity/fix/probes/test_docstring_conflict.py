import sys
import subprocess
from types import SimpleNamespace
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "plugins" / "factory"))
from factory_cli import facts, fair_base, verify_judge as judge


def test_docstring_conflict(tmp_path, monkeypatch):
    command = "python3 -B -m unittest -v"
    assert facts.recognised(command)
    (tmp_path / "test_unit.py").write_text(
        "import product, unittest\nclass T(unittest.TestCase):\n"
        " def test_A(self):\n  'check A'\n  self.assertTrue(product.a)\n"
        " def test_B(self):\n  'check B'\n  self.assertFalse(product.a)\n"
    )
    def run(a):
        (tmp_path / "product.py").write_text(f"a={a}\n")
        out = subprocess.run(command.split(), cwd=tmp_path, capture_output=True, text=True)
        assert out.returncode == 1
        return dict(code=1, output=out.stderr, result="fail", detail="")
    before, after = run(False), run(True)
    assert "FAIL: test_A" in before["output"] and "FAIL: test_B" in after["output"]
    banner = "=" * 70
    after["output"] = after["output"].partition(banner)[0] + banner + before["output"].partition(banner)[2]
    assert "check B ... FAIL" in after["output"] and "FAIL: test_A" in after["output"]
    monkeypatch.setattr(fair_base, "changed_paths", lambda *_: ["product.py"])
    side = SimpleNamespace(ctx=SimpleNamespace(project=tmp_path), sha="HEAD")
    files = frozenset({"test_unit.py", "product.py"})
    item = judge._judge_units("test", command, before, after, side, files)
    item = item or judge._judge_configured("test", command, before, after)
    unrelated = dict(check="example", result="pass", detail="base exit 1, change exit 0")
    assert judge._outcome([unrelated, item]) == "environment", item

