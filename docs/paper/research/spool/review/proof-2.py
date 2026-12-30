from pathlib import Path
import json
import os
import signal
import subprocess
import sys


def test_pending_dependency_does_not_hide_a_ready_sibling(tmp_path):
    cli = Path.cwd() / "plugins/factory/bin/factory"

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    def run(*args, interrupt=False):
        env = os.environ.copy()
        if interrupt:
            env["FACTORY_FAULT"] = "kill:.factory/queue/state.json"
        p = subprocess.run([sys.executable, str(cli), *args], cwd=tmp_path,
                           capture_output=True, text=True, env=env)
        if interrupt:
            assert p.returncode == -signal.SIGKILL
            return
        assert p.returncode == 0, p.stdout
        return json.loads(p.stdout)

    def ticket(key, title, requirement, extra=""):
        path = tmp_path / "backlog" / (key + ".md")
        path.write_text(f"---\ntitle: {title}\nstatus: open\n{extra}---\n\n{requirement}\n")

    git("init", "-q", "-b", "main")
    git("config", "user.name", "test")
    git("config", "user.email", "test@example.invalid")
    (tmp_path / "backlog").mkdir()
    ticket("a1", "Packaging", "Count boxes.")
    ticket("delivery", "Shipping", "Calculate postage.", "after: [a1, z9]\n")
    git("add", ".")
    git("commit", "-qm", "Initial batch")
    run("setup", "--portable", "--commit")
    run("queue", "sync")
    assert run("next", "--ticket", "delivery")["ticket"] == "a1"
    ticket("z9", "Warehouse", "Count bins.")
    run("queue", "sync", interrupt=True)
    assert (tmp_path / ".factory/tickets/z9/ticket.md").is_file()
    assert run("next")["ticket"] == "a1"
    assert run("next", "--ticket", "delivery")["ticket"] == "a1"
