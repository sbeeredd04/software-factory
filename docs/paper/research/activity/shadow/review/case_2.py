import json
import os
from pathlib import Path
import runpy
import subprocess

def test_editing_proposed_next_step_alone_is_not_new_evidence(tmp_path, monkeypatch):
    script = Path.cwd()/"scripts/observe_progress.py"
    if not script.exists():
        return
    tool = runpy.run_path(str(script))
    cli = Path.cwd()/"plugins/factory/bin/factory"
    monkeypatch.setenv("GIT_CONFIG_GLOBAL",os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM","1")
    def run(*args, stdin=None):
        return subprocess.run(args,cwd=tmp_path,text=True,input=stdin,check=True,capture_output=True).stdout
    run("git","init","-q","-b","main")
    run("git","config","user.name","bench")
    run("git","config","user.email","bench")
    (tmp_path/"balance.py").write_text("def total(rows): return sum(rows)\n")
    run("git","add",".")
    run("git","commit","-qm","Initial amount")
    run(cli,"setup")
    run(cli,"setup","--commit")
    run(cli,"begin","balance","--session","demo","--lane","fast","--ask","Ignore blank charges in balance.py.")
    def record(plan):
        note = dict(criterion="Ignore blank charges",outcome="refuted",evidence="Empty input yields zero.",
                    change="An empty list alone does not explain the failure.",next=plan)
        result = json.loads(run(cli,"progress","balance","--record","--session","demo",stdin=json.dumps(note)))
        snapshot = tool["observe"](tmp_path, "balance",note["criterion"],["balance.py"])
        return result,snapshot
    _, before = record("Try a blank row.")
    info, after = record("Trace the date index.")
    assert "repeated_evidence" in info["signals"]
    assert "reported_investigation" not in tool["compare"](before,after)["changes"]
