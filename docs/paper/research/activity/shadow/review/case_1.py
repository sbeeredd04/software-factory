import runpy
import json
import subprocess
from pathlib import Path

def test_dont_lose_refuted_criterion_when_another_note_arrives(tmp_path,monkeypatch):
    path = Path.cwd() / "scripts/observe_progress.py"
    if not path.exists():
        return
    tool = runpy.run_path(str(path))
    cli = str(Path.cwd() / "plugins/factory/bin/factory")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL","/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM","1")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID","demo")
    def cmd(*args,stdin=None):
        return subprocess.run(args, cwd=tmp_path, input=stdin, capture_output=True,text=True,check=True).stdout
    cmd("git","init","-q","-b","main")
    cmd("git","config","user.name","bench")
    cmd("git","config","user.email","bench")
    (tmp_path/"balance.py").write_text("def net(rows): return sum(rows)\n")
    cmd("git","add",".")
    cmd("git","commit","-qm","Initial amount")
    cmd(cli,"setup")
    cmd(cli,"setup","--commit")
    cmd(cli,"begin","balance","--session","demo","--lane","fast","--ask","Ignore blank charges in balance.py. Keep the reports.")
    def snapshot():
        return tool["observe"](tmp_path,"balance","Ignore blank charges",["balance.py"])
    before = snapshot()
    for key,outcome,evidence,change in [
        ("Ignore blank charges","refuted","Empty input yields zero.","An empty list alone does not explain failure."),
        ("Keep the reports","observed","Reports call net directly.","A second caller also needs tests.")]:
        note = dict(criterion=key,outcome=outcome,evidence=evidence,change=change,next="Try a blank row.")
        result = json.loads(cmd(cli,"progress","balance","--record","--session","demo",stdin=json.dumps(note)))
        assert result["recorded"]
    result = tool["compare"](before,snapshot())
    assert result["signal"] != "no_new_evidence", "A recorded on-criterion refutation was lost."
