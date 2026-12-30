import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path.cwd() / "plugins" / "factory"))
from factory_cli import fair_base, verify_judge, verify_shell


def test_conflicting_failure_names(tmp_path, monkeypatch):
    (tmp_path / "test_unit.py").write_text(
        "import unittest, product\nclass T(unittest.TestCase):\n"
        " def test_A(self): self.assertTrue(product.value)\n"
        " def test_B(self): self.assertFalse(product.value)\n"
    )
    cmd = "python3 -B -m unittest -v"
    def run(value):
        (tmp_path / "product.py").write_text(f"value={value}\n")
        r = verify_shell.run_shell(cmd, tmp_path, 15)
        assert r["code"] == 1
        return r
    base, head = run(False), run(True)
    # The verbose runner says B failed and A was ok, but the report only lists A.
    rule = "=" * 70 + "\n"
    head["output"] = head["output"].split(rule)[0] + rule + base["output"].split(rule)[1]
    assert "test_unit.T.test_B) ... FAIL" in head["output"]
    assert "FAIL: test_A (test_unit.T.test_A)" in head["output"]
    monkeypatch.setattr(fair_base, "changed_paths", lambda *_: ["product.py"])
    side = SimpleNamespace(ctx=SimpleNamespace(project=tmp_path), sha="HEAD")
    files = frozenset({"product.py", "test_unit.py"})
    item = (verify_judge._judge_units("test", cmd, base, head, side, files)
            or verify_judge._judge_configured("test", cmd, base, head))
    assert item["result"] == "error", item
