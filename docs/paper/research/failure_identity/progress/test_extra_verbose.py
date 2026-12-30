from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys

sys.path.insert(0, str(Path.cwd() / "plugins" / "factory"))
from factory_cli import verify_judge as judge


def test_extra_verbose_failure(tmp_path, monkeypatch):
    command = "python3 -B -m unittest -v"
    (tmp_path / "test_unit.py").write_text(
        "import unittest, product\n"
        "class T(unittest.TestCase):\n"
        "    def test_values(self):\n"
        "        with self.subTest(x=1): self.fail()\n"
        "        with self.subTest(): self.assertTrue(product.ok)\n"
    )
    def report(ok):
        (tmp_path / "product.py").write_text(f"ok={ok}\n")
        proc = subprocess.run(command.split(), cwd=tmp_path, capture_output=True, text=True)
        assert proc.returncode == 1
        return proc.stderr

    before, after = report(True), report(False)
    divider = "=" * 70 + "\n"
    progress = after.split(divider, 1)[0]
    assert progress.count(" ... FAIL") == 2
    base = dict(code=1, result="fail", detail="", output=before)
    head = dict(base, output=progress + divider + before.split(divider, 1)[1])
    side = SimpleNamespace(ctx=SimpleNamespace(project=tmp_path), sha="HEAD")
    monkeypatch.setattr(judge.fair_base, "changed_paths", lambda *_: ["product.py"])
    item = judge._judge_units("test", command, base, head, side, frozenset({"test_unit.py", "product.py"}))
    evidence = [{"check": "example", "result": "pass", "detail": "base exit 1, change exit 0"}]
    if item:
        evidence.append(item)
    assert judge._outcome(evidence) == "environment", item
