import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path.cwd() / "plugins" / "factory"))
from factory_cli import fair_base, verify_judge, verify_shell


def test_discovery_order(tmp_path, monkeypatch):
    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "__init__.py").touch()
    (tests / "test_unit.py").write_text(
        "import unittest\nclass T(unittest.TestCase):\n def test_known(self): self.fail()\n"
    )
    monkeypatch.setattr(fair_base, "changed_paths", lambda *_: [])
    side = SimpleNamespace(ctx=SimpleNamespace(project=tmp_path), sha="HEAD")
    files = frozenset({"tests/__init__.py", "tests/test_unit.py"})
    for flags in ["-s tests -t .", "-t . -s tests"]:
        cmd = "python3 -B -m unittest discover " + flags
        runs = [verify_shell.run_shell(cmd, tmp_path, 15) for _ in range(2)]
        assert all(o["code"] == 1 and "tests.test_unit.T.test_known" in o["output"] for o in runs)
        item = (verify_judge._judge_units("test", cmd, *runs, side, files)
                or verify_judge._judge_configured("test", cmd, *runs))
        assert item["result"] == "inconclusive", (flags, item)
