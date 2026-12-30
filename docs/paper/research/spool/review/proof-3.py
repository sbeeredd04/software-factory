import json
from pathlib import Path
import signal
import subprocess
import sys
import os


def test_confirmed_goal_keeps_its_independent_prerequisite(tmp_path):
    cli = Path.cwd() / "plugins/factory/bin/factory"
    def call(*args, fault=False):
        env = os.environ.copy()
        if fault:
            env["FACTORY_FAULT"] = "kill:.factory/queue/state.json"
        p = subprocess.run([sys.executable, "-B", str(cli), *args], cwd=tmp_path, env=env,
                           capture_output=True, text=True)
        if fault:
            assert p.returncode == -signal.SIGKILL
            return
        assert p.returncode == 0, p.stdout
        return json.loads(p.stdout)

    sources = tmp_path / "backlog"
    sources.mkdir()
    (sources / "a1.md").write_text("---\ntitle: Address validation\n---\nCheck street addresses.\n")
    (sources / "delivery.md").write_text("---\ntitle: Shipping labels\nafter: [a1, z1]\n---\nPrint labels.\n")
    for args in (["init", "-qb", "main"], ["config","user.name","test"],
                 ["config","user.email","test@example.invalid"], ["add","."], ["commit","-qm","Seed"]):
        subprocess.run(["git", *args], cwd=tmp_path, check=True)
    call("setup", "--portable", "--commit")
    call("queue", "sync")
    assert call("next", "--ticket", "delivery")["ticket"] == "a1"
    (sources / "z1.md").write_text("---\ntitle: Postal rate\n---\nCalculate cost.\n")
    call("queue", "sync", fault=True)
    assert call("next")["ticket"] == "a1"
    assert call("next", "--ticket", "delivery")["ticket"] == "a1"
