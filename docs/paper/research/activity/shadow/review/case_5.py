import json
import os
from pathlib import Path
import runpy
import subprocess

def test_same_answer_to_two_distinct_policy_questions(tmp_path, monkeypatch):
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
    def advance(phase,*args):
        run(cli,"run","advance","balance",phase,"--session","demo",*args)
    def decide(question):
        advance("parked","--question",question)
        advance("ground","--answer","Yes")
        advance("plan")
        return tool["observe"](tmp_path,"balance","Ignore blank charges",["balance.py"])
    before = decide("Should blank charges include whitespace?")
    after = decide("Should blank charges also include null values?")
    result = tool["compare"](before,after)
    assert result["signal"] != "no_new_evidence"
