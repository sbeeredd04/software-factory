"""Deterministic contract checks against an isolated candidate tree, outside worker timing."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile


def verify(plugin):
    with tempfile.TemporaryDirectory() as temp:
        p = Path(temp)
        def run(*args):
            return subprocess.check_output(args, cwd=p, text=True).strip()

        def call(*args, data=None, error=None):
            out = subprocess.run([plugin/"bin/sstack", *args], cwd=p,
                                 input=json.dumps(data) if data is not None else None, capture_output=True, text=True)
            result=json.loads(out.stdout)
            if error:
                assert out.returncode and result.get("error",{}).get("code")==error, result
            else:
                assert out.returncode==0, result
            return result

        run("git","init","-qb","main")
        for k,v in (("user.name","test"),("user.email","test@example.invalid"),("commit.gpgsign","false")):
            run("git","config",k,v)
        (p/"sample.py").write_text("value=4\n")
        run("git","add","sample.py")
        run("git","commit","-qm","initial example")
        call("setup")
        call("config","set-checks","--test","python3 -m unittest")
        call("setup","--commit")
        session = ("--session","lead")
        call("begin","trip",*session,"--lane","fast","--ask","Private source text")
        args = ("assignment","trip",*session)
        brief = dict(objective="deliver",criteria=["a","b"],remaining=["b"],protected=["c"],next="test b")
        original=call(*args,"--prepare",data=brief)
        assert set(original)=={"ticket","schema","brief","revision"} and original["brief"]==brief
        assert "Private source text" not in json.dumps(original)
        assert call(*args,"--export")==original
        changed={**brief,"protected":["d"]}
        call(*args,"--prepare",data=changed,error="scope_changed")
        branch=run("git","branch","--show-current")
        run("git","switch","-qc","wrong-branch")
        call(*args,"--prepare",data=brief,error="wrong_checkout")
        run("git","switch","-q",branch)
        (p/"other.py").write_text("tracking=True\n")
        call(*args,"--prepare",data={**brief,"next":"different"}, error="stale_assignment")
        (p/"other.py").unlink()
        assert call(*args,"--export")==original
        call("run","job","trip","--job","flight","--state","started",*session)
        call(*args,"--export",error="stale_assignment")
        updated=call(*args,"--prepare","--revise",data=changed)
        assert updated["brief"]==changed
        call("run","release","trip",*session)
        proc=subprocess.run([plugin/"bin/sstack",*args,"--prepare"],cwd=p,text=True,capture_output=True,input=json.dumps(brief))
        assert proc.returncode and "error" in json.loads(proc.stdout)
        assert not (p/"sstack-handoffs").exists()
        return dict(schema=1, public_fields_only=True, export_equivalent=True, scope_change_blocked=True,
                    wrong_branch_blocked=True, dirty_revision_preserves_previous=True,
                    changed_evidence_invalidates_export=True, explicit_revision=True, released_owner_blocked=True,
                    creates_no_shared_file=True)


if __name__=="__main__":
    print(json.dumps(verify(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
