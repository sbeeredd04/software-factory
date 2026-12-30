"""Replay discovery in clean projects using only the archived handoff files."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from trial import digest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]


def probe(plugin, root, contents):
    project=root/"test"
    project.mkdir()
    def call(*args):
        row=subprocess.run([plugin/"bin/sstack",*args],cwd=project,input='{"source":"resume"}',
                           text=True,capture_output=True,check=True)
        return json.loads(row.stdout)
    if contents is not None:
        (project/"sstack-handoffs").mkdir()
        (project/"sstack-handoffs/gallery.json").write_text(contents)
    listing=call("assignment")
    message=call("status","--hook")["hookSpecificOutput"]["additionalContext"]
    return dict(available=listing["available"], invalid=listing.get("invalid_handoffs"),
                claims_available="A handoff is available" in message, mentions_check="sstack assignment" in message)


def replay():
    versions=json.loads((HERE/"versions.json").read_text())
    trace=json.loads((HERE/"records/first-candidate.json").read_text())
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory)
        core=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT/"plugins/factory"
        prior=root/"plugins/factory"
        shutil.copytree(core,prior,ignore=shutil.ignore_patterns("__pycache__"))
        subprocess.run(["git","apply","-R",str(HERE/"discovery.patch")],cwd=root,check=True)
        assert digest(prior)==versions["prior"]
        result=dict(schema=1,prior=versions["prior"],repaired=digest(core),observations=[])
        for i,t in enumerate(trace["trace"][2:-1]):
            key=trace["snapshots"][t["head"]]
            files=json.loads((HERE/"records"/(key+".json")).read_text())["files"]
            contents=files.get("sstack-handoffs/gallery.json")
            row=dict(revision=t["head"],snapshot=key)
            for name,plugin in (("before",prior),("after",core)):
                checkout=root/(name+str(i))
                checkout.mkdir()
                row[name]=probe(plugin,checkout,contents)
            result["observations"].append(row)
        return result


if __name__=="__main__":
    print(json.dumps(replay(),indent=2,sort_keys=True))
