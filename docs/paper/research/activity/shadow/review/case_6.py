import runpy
import subprocess
from pathlib import Path

def test_partial_scope_does_not_rule_out_progress(tmp_path,monkeypatch):
    path = Path.cwd() / "scripts/observe_progress.py"
    if not path.exists() or "missing reference as unknown" not in " ".join((Path.cwd()/"docs/PRD.md").read_text().split()):
        return
    tool = runpy.run_path(str(path))
    cli = str(Path.cwd() / "plugins/factory/bin/factory")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL","/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM","1")
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID","demo")
    def cmd(*args):
        return subprocess.run(args, cwd=tmp_path, capture_output=True,text=True,check=True).stdout
    cmd("git","init","-q","-b","main")
    cmd("git","config","user.name","bench")
    cmd("git","config","user.email","bench")
    (tmp_path/"balance.py").write_text("from currency import places\ndef net(rows): return round(sum(rows), places)\n")
    cmd("git","add",".")
    cmd("git","commit","-qm","Initial amount")
    cmd(cli,"setup")
    cmd(cli,"setup","--commit")
    cmd(cli,"begin","balance","--session","demo","--lane","fast","--ask","Ignore blank charges in balance.py")
    def snapshot():
        return tool["observe"](tmp_path,"balance","Ignore blank charges",["balance.py","currency.py"])
    result = tool["compare"](snapshot(),snapshot())
    assert result["signal"] != "no_new_evidence", "currency.py is a missing reference in a two-file watch"
