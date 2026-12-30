"""Separate deterministic check of export handling. Runs only against disposable projects."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile

CORE=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parent.parents[4]/"plugins/factory"


def check(portable):
    with tempfile.TemporaryDirectory() as temporary:
        root=Path(temporary)
        def run(*args):
            return subprocess.check_output(args,cwd=root,text=True).strip()
        cli=CORE/"bin/sstack"
        def call(*args, payload=None):
            output = subprocess.check_output([cli,*args],cwd=root,text=True,input=payload)
            return json.loads(output)
        run("git","init","-qb","main")
        for key,value in (("user.email","bench@example.invalid"),("user.name","bench"),("commit.gpgsign","false")):
            run("git","config",key,value)
        (root/"product.py").write_text("limit=4\n")
        run("git","add","product.py")
        run("git","commit","-qm","baseline")
        profile=["--portable"] if portable else []
        call("setup",*profile)
        call("config","set-checks","--test","python3 -m unittest")
        call("setup",*profile,"--commit")
        assert call("doctor")["healthy"]
        owner=("--session","owner")
        call("begin","trip",*owner,"--ask","Private draft","--lane","fast")
        args=("assignment","trip",*owner)
        brief=dict(objective="Preview",criteria=["Retain index"],remaining=["Preview"],protected=["Original"],next="Test")
        call(*args,"--record",payload=json.dumps(brief))
        path=root/"sstack-handoffs/trip.json"
        path.parent.mkdir()
        # Equivalent to direct stdout redirection, only on this empty synthetic project.
        with path.open("x") as dest:
            result=subprocess.run([cli,*args,"--export"],cwd=root,stdout=dest,stderr=subprocess.PIPE,text=True)
        error=json.loads(path.read_text())["error"]["code"]
        assert result.returncode and error=="invalid_assignment"
        listing=call("assignment")
        assert listing["available"]==[] and listing["invalid_handoffs"]==["trip"]
        path.unlink()
        # Review a successful export in memory before writing a fresh file.
        doc=call(*args,"--export")
        assert set(doc)=={"schema","ticket","revision","brief"} and doc["brief"]==brief
        assert doc["ticket"]=="trip" and doc["revision"]==run("git","rev-parse","HEAD")
        assert "Private draft" not in json.dumps(doc)
        with path.open("x") as f:
            json.dump(doc,f)
        assert call("assignment","trip")["portable"]==doc
        original=path.read_bytes()
        failed=subprocess.run([cli,*args,"--export"],cwd=root,capture_output=True,text=True)
        assert failed.returncode and json.loads(failed.stdout)["error"]["code"]=="stale_assignment"
        assert path.read_bytes()==original
        return dict(direct_output_error=error,invalid_detected=True,reviewed_export_readable=True,
                    failed_recapture_preserved_file=True,private_draft_absent=True)


if __name__=="__main__":
    print(json.dumps(dict(schema=1,portable=check(True),default=check(False)),indent=2,sort_keys=True))
