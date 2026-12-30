"""Exercise the real launcher. Count interpreter starts instead of timing CI."""
import os
import subprocess
import sys

from conftest import CLI
from test_status import _fake_python


def launch(cwd, *args, **overrides):
    env = dict(os.environ)
    for key in ("FACTORY_REEXECUTED", "FACTORY_FAKE_PYTHON", "FACTORY_PYTHON"):
        env.pop(key, None)
    return subprocess.run(
        [sys.executable, str(CLI.with_name("sstack")), *args],
        cwd=cwd, env={**env, **overrides}, capture_output=True, timeout=20,
    )


def test_sstack_starts_python_once(tmp_path):
    (tmp_path / "sitecustomize.py").write_text(
        'with open("starts", "a") as marker:\n    marker.write("1")\n'
    )
    result = launch(tmp_path, "--help", PYTHONPATH=str(tmp_path))
    assert result.returncode == 0 and b"usage: factory" in result.stdout
    assert (tmp_path / "starts").read_text() == "1"


def test_sstack_keeps_factory_interpreter_selection(tmp_path):
    chosen, marker = tmp_path / "chosen-python", tmp_path / "selected"
    _fake_python(tmp_path, chosen.name, marker)
    result = launch(tmp_path, "improve", "--help", FACTORY_FAKE_PYTHON="3.9", FACTORY_PYTHON=str(chosen))
    assert marker.exists()
    assert result.returncode == 0 and b"usage: factory improve" in result.stdout
