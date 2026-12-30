from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import pytest
sys.path.insert(0, str(Path.cwd() / "plugins/factory"))
from factory_cli import facts, fair_base, verify_judge as judge

def test_subtest_conflict(tmp_path, monkeypatch):
    tree = tmp_path
    command = "python3 -B -m unittest -v"
    body = ' def test_data(self):\n  "check value"\n  for v in [1,2]:\n   with self.subTest(v=v): self.assertNotEqual(v,product.bad)\n'
    monkeypatch.setattr(fair_base, "changed_paths", lambda *_: ["product.py"])
    side = SimpleNamespace(ctx=SimpleNamespace(project=tree), sha="HEAD")
    (tree / "test_unit.py").write_text("import unittest,product\nclass T(unittest.TestCase):\n" + body)
    def run(n):
        (tree / "product.py").write_text(f"bad={n}\n")
        p = subprocess.run(command.split(),cwd=tree,capture_output=True,text=True)
        assert p.returncode==1 and "FAILED (" in p.stderr, p.stderr
        return dict(code=1,output=p.stderr,result="fail",detail="")
    before, after = run(1), run(2)
    assert facts.recognised(command)
    def outcome(head):
        args = ("test",command,before,head)
        verdict = judge._judge_units(*args,side,frozenset({"test_unit.py","product.py"})) or judge._judge_configured(*args)
        return judge._outcome([{"check":"independent example","result":"pass"}, verdict])
    spl = "=" * 70 + "\n"
    progress = after["output"].split(spl,1)[0]
    traceback = before["output"].split(spl,1)[1]
    assert "(v=2)" in progress and "(v=1)" in traceback
    mixed = progress + spl + traceback
    assert outcome(dict(after,output=mixed))=="environment",mixed
