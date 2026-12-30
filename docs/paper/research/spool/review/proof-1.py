from pathlib import Path
import os
import subprocess
import sys
import signal
import json


def test_interrupted_prerequisite_must_not_hide_ready_sibling(tmp_path):
    cli = Path.cwd() / "plugins/factory/bin/factory"
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)
    def run(*args, crash=False):
        env = dict(os.environ)
        if crash:
            env["FACTORY_FAULT"] = "kill:.factory/queue/state.json"
        proc = subprocess.run([sys.executable, str(cli), *args], cwd=tmp_path, env=env, capture_output=True)
        if crash:
            assert proc.returncode == -signal.SIGKILL
            return
        assert proc.returncode == 0, proc.stdout
        return json.loads(proc.stdout)
    git("init","-q","-b","main")
    git("config","user.name","test")
    git("config","user.email","test@example.invalid")
    git("commit","-qm","Initial","--allow-empty")
    run("setup", "--portable", "--commit")
    backlog = tmp_path / "backlog"
    backlog.mkdir()
    blocked = backlog / "z9.md"
    blocked.write_text("---\ntitle: Packaging\n---\n\nPrint labels.\n")
    run("queue", "sync", crash=True)
    blocked.write_text("---\ntitle: Packaging\nlabels: [needs-human]\n---\n\nPrint labels.\n")
    (backlog / "b2.md").write_text("---\ntitle: Inventory\n---\n\nCount bins.\n")
    (backlog / "delivery.md").write_text("---\ntitle: Delivery\nafter: [z9, b2]\n---\n\nPrepare a dispatch.\n")
    run("queue", "sync")
    assert run("next", "--ticket", "b2")["ticket"] == "b2"
    assert run("next", "--ticket", "delivery")["ticket"] == "b2"
