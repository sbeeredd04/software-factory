import json
import subprocess
import sys
from pathlib import Path

def test_unrelated_assignment_survives_queue_error(tmp_path):
    cli = Path.cwd() / "plugins/factory/bin/factory"
    def call(*args):
        p = subprocess.run([sys.executable, str(cli), *args], cwd=tmp_path, capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
    backlog = tmp_path / "backlog"
    backlog.mkdir()
    (backlog / "a.md").write_text("---\ntitle: Pay slip\n---\nShow hours.\n")
    assert call("queue", "sync")[0] == 0
    own = tmp_path / ".factory/tickets/local"
    own.mkdir(parents=True)
    (own / "ticket.md").write_text("---\nkind: feature\n---\n\nCount bins.\n")
    assert call("next", "--ticket", "local")[1]["ticket"] == "local"
    (backlog / "tool.py").write_text("# independent local helper\n")
    assert call("queue", "sync")[1]["error"]["code"] == "invalid_queue_dir"
    rc, decision = call("next", "--ticket", "local")
    assert rc == 0 and decision.get("ticket") == "local", decision
