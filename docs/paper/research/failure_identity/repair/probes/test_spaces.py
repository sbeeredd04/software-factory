import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path.cwd() / "plugins/factory"))
from factory_cli.verify_shell import run_check
from factory_cli.verify_judge import _judge_units, _judge_configured, _outcome

def commit_base(tmp_path):
    for args in (["init", "-q"], ["add", "."], ["-c", "user.name=bench", "-c", "user.email=bench", 
                    "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "base"]):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)
    return SimpleNamespace(ctx=SimpleNamespace(project=tmp_path), sha="HEAD")

def test_unittest_command_token_spacing(tmp_path):
    command = "python3 -B -m  unittest"
    tests = tmp_path / "test_mod.py"
    tests.write_text("import product, unittest\nclass T(unittest.TestCase):\n    def test_A(self): self.assertTrue(product.a)\n    def test_B(self): self.assertFalse(product.a)\n")
    (tmp_path / "product.py").write_text("a=False\n")
    side = commit_base(tmp_path)
    before = run_check(command, tmp_path, 15)
    (tmp_path / "product.py").write_text("a=True\n")
    after = run_check(command, tmp_path, 15)
    assert before["code"] == after["code"] == 1
    assert "FAIL: test_A" in before["output"] and "FAIL: test_B" in after["output"]
    files = frozenset({"test_mod.py", "product.py"})
    item = _judge_units("test", command, before, after, side, files) or _judge_configured("test", command, before, after)
    example = dict(check="independent-example", result="pass", command="", detail="base exit 1, change exit 0")
    assert _outcome([example, item]) != "pass", item