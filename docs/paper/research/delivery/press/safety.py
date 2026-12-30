"""Check replacement under a held ticket in disposable Git projects, outside worker clocks."""
from pathlib import Path
import json
import os
import signal
import subprocess
import sys
import tempfile


def exercise(core, portable):
    with tempfile.TemporaryDirectory() as directory:
        project=Path(directory)
        cli=core/"bin/sstack"

        def git(*args):
            return subprocess.check_output(["git",*args],cwd=project,text=True).strip()

        def call(*args, data=None, refusal=None):
            proc=subprocess.run([cli,*args],input=None if data is None else json.dumps(data),
                                cwd=project,text=True,capture_output=True)
            row=json.loads(proc.stdout)
            if refusal:
                assert proc.returncode and row["error"]["code"]==refusal, row
            else:
                assert proc.returncode==0, row
            return row

        git("init","-qb","main")
        for key,val in (("user.name","bench"),("user.email","bench@example.invalid"),("commit.gpgsign","false")):
            git("config",key,val)
        (project/"inventory.py").write_text("stock=7\n")
        git("add","inventory.py")
        git("commit","-qm","initial")
        setup=["setup"]+(["--portable"] if portable else [])
        call(*setup)
        call("config","set-checks","--test","python3 -m unittest")
        call(*setup,"--commit")
        assert call("doctor")["healthy"]
        session=["--session","lead"]
        call("begin","labels",*session,"--lane","fast","--ask","Private source")
        args=["assignment","labels",*session]
        brief=dict(objective="Labels",criteria=["Local preview"],remaining=["Preview"],
                   protected=["Keep all identifiers"],next="Check names",decisions=["Smallest first"])
        dest=project/"sstack-handoffs/labels.json"
        call(*args,"--save",refusal="stale_assignment")
        assert not dest.exists()
        call(*args,"--record",data=brief)
        preview=call(*args,"--export")
        assert call(*args,"--save")["saved"]
        old=dest.read_bytes()
        assert json.loads(old)==preview and b"Private source" not in old
        git("add","sstack-handoffs")
        git("commit","-qm","retain first reviewed decision")
        call(*args,"--save",refusal="stale_assignment")
        replacement={**brief,"decisions":["Largest first"]}
        call(*args,"--record",data=replacement)
        updated=call(*args,"--export")
        assert updated["brief"]==replacement
        other=["assignment","labels","--session","other","--save"]
        assert subprocess.run([cli,*other],cwd=project,capture_output=True).returncode!=0
        dirty=project/"extra.txt"
        dirty.write_text("unrelated work")
        call(*args,"--save",refusal="stale_assignment")
        dirty.unlink()
        assert dest.read_bytes()==old
        status=git("status","--porcelain","--untracked-files=all")
        failures=[]
        for kind in ("enospc","ebusy","kill"):
            proc=subprocess.run([cli,*args,"--save"],cwd=project,capture_output=True,
                                env={**os.environ,"FACTORY_FAULT":kind+":sstack-handoffs/labels.json"})
            assert proc.returncode!=0
            if kind=="kill":
                assert proc.returncode==-signal.SIGKILL
            assert dest.read_bytes()==old and call(*args)["portable"]==preview
            assert sorted(dest.parent.iterdir())==[dest] and git("status","--porcelain","--untracked-files=all")==status
            failures.append(dict(fault=kind,status=proc.returncode,original_intact=True))
        assert call(*args,"--save")["saved"]
        assert json.loads(dest.read_bytes())==updated and call(*args)["portable"]==updated
        assert b"Private source" not in dest.read_bytes()
        call(*args,"--record",data=replacement)
        assert not call(*args,"--save")["saved"]
        # An independent edit after recording invalidates the local evidence.
        dest.write_bytes(old)
        call(*args,"--save",refusal="stale_assignment")
        assert dest.read_bytes()==old
        dest.unlink()
        target=project/"inventory.py"
        dest.symlink_to(target)
        call(*args,"--save",refusal="invalid_assignment")
        assert target.read_text()=="stock=7\n"
        return dict(interruptions=failures, recovery=True, ownership_checked=True, private_source_excluded=True,
                    external_edit_preserved=True, symlink_refused=True, idempotent_after_review=True)


if __name__=="__main__":
    core=Path(sys.argv[1]).resolve()
    print(json.dumps(dict(schema=1, default=exercise(core,False), portable=exercise(core,True)),
                     sort_keys=True,indent=2))
