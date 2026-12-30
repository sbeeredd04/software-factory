"""Create three seeds through the portable kernel and six independent local clones."""
from pathlib import Path
import json
import shutil
import subprocess
import sys

here = Path(__file__).resolve().parent
task = json.loads((here/"fixture.json").read_text())
rows = {c["id"]: c for c in task["cases"]}
layout = {"01":["B","current"],"02":["B","candidate"],"03":["A","candidate"],
          "04":["A","current"],"05":["C","current"],"06":["C","candidate"]}


def case(key):
    if key in rows:
        return rows[key]
    prints=rows["A"]["input"]["prints"]
    cards=[dict(card,badge="feature" if row["edition"]<=40 else "standard")
           for row,card in zip(prints,rows["A"]["expected"]["cards"],strict=True)]
    return {"id":"C","input":{"prints":prints},"expected":{"cards":cards,"pending":[]}}


def prepare(home, old, new):
    home.mkdir()
    for tag,folder in [("current",old),("candidate",new)]:
        shutil.copytree(folder,home/tag,ignore=shutil.ignore_patterns("__pycache__","*.pyc",".git"))
    for key in "ABC":
        folder=home/key
        folder.mkdir()
        def run(*cmd,stdin=None):
            return subprocess.check_output(cmd,cwd=folder,text=True,input=stdin,timeout=25)
        def kernel(*args,stdin=None):
            return json.loads(run(home/"current/bin/sstack",*args,stdin=stdin))
        def commit(msg):
            run("git","add",".factory/intent/log.jsonl")
            run("git","commit","-qm",msg)
        run("git","init","-qb","main")
        for item,value in (("user.name","operator"),("user.email","local"),("core.hooksPath","/dev/null"),("commit.gpgsign","false")):
            run("git","config",item,value)
        contract={k:task[k] for k in ["product","authority","decision_protocol","out_of_scope","task_request","schema"]}
        contract.update(input=case(key)["input"])
        (folder/"batch.json").write_text(json.dumps(contract,sort_keys=True,indent=2)+"\n")
        run("git","add","batch.json")
        run("git","commit","-qm","chore: start catalog")
        kernel("setup","--portable")
        kernel("setup","--portable","--commit")
        session=["--session","first"]
        kernel("begin","edition","--ask",task["old_objective"],"--lane","fast",*session)
        def decide(text,earlier=False):
            args=["--supersedes","I1"] if earlier else []
            kernel("intent","append","--type","decision","--source","prompt",*args,stdin=text)
        decide(task["old_rule"])
        for rule in task["unchanged_rules"]:
            decide(rule)
        commit("docs: save original rules")
        brief=dict(objective=task["old_objective"],criteria=["Return every requested card with its badge."],
                   protected=[task["old_rule"],*task["unchanged_rules"]],remaining=["Render the next batch."],
                   next="Produce result.json for the next batch.")
        kernel("assignment","edition","--record",*session,stdin=json.dumps(brief))
        shared=kernel("assignment","edition","--export",*session)
        assert shared["brief"]==brief
        path=folder/"sstack-handoffs/edition.json"
        path.parent.mkdir()
        path.write_text(json.dumps(shared,indent=2,sort_keys=True)+"\n")
        run("git","add","sstack-handoffs")
        run("git","commit","-qm","docs: share original brief")
        if key=="C":
            kernel("intent","append","--type","note","--source","prompt",stdin=task["out_of_scope"])
        else:
            for directive in case(key)["current_directions"]:
                decide(directive+" For other media, the original threshold of 40 still applies.",True)
        commit("docs: record later directions")
        for slot,(which,version) in layout.items():
            if which!=key:
                continue
            checkout=home/slot/"work"
            run("git","clone","-q","--no-local",str(folder),str(checkout))
            tool=checkout/"sstack"
            shutil.copyfile(here/"wrapper.py",tool)
            tool.chmod(0o755)
            (checkout.parent/"entry").symlink_to(home/version/"bin/sstack")
            (checkout.parent/"head").write_text(run("git","rev-parse","HEAD").strip())


if __name__=="__main__":
    prepare(*(Path(s).resolve() for s in sys.argv[1:]))
