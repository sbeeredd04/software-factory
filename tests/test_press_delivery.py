"""Local reproducibility checks for the Press study. No host invocation."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1] / "docs/paper/research/delivery/press"


def local(program):
    subprocess.run([sys.executable, "-B", "-c", program], cwd=HERE, check=True)


def test_press_correction_changes_even_pass_order_only():
    local("""
from grade import press_cases
new=list(press_cases())
old=list(press_cases(False))
assert len(new)==len(old)==1629
assert [sum(a[2][i]!=b[2][i] for a,b in zip(new,old)) for i in range(3)]==[186]*3
for (args,source,after),(oldargs,previous,before) in zip(new,old):
    assert (args,source)==(oldargs,previous)
    assert sorted(after[0])==sorted(before[0])
    assert [(t,ids if t%2 else ids[::-1]) for t,ids in before[2]]==after[2]
    assert after[1]==[f"{i}/{name}#{t}" for t,name,i in after[0]]
""")


def test_press_reports_match_spec_and_include_varied_inputs():
    local("""
from collections import Counter
from pathlib import Path
import desk_oracle, exhibit_oracle, welcome_oracle
text=Path("request.md").read_text()
keys=set()
count=0
for module in (desk_oracle,exhibit_oracle,welcome_oracle):
    cases=Counter(name for name,arg,answer in module.cases())
    assert min(cases.values())>=22 and not keys.intersection(cases)
    assert all(name in text for name in cases)
    keys.update(cases)
    count+=sum(cases.values())
assert len(keys)==360 and count==11100
""")


def test_press_storage_and_phases_remain_separate():
    data=json.loads((HERE/"safety.json").read_text())
    for profile in ("default","portable"):
        row=data[profile]
        assert row["recovery"] and row["external_edit_preserved"]
        assert row["symlink_refused"] and row["private_source_excluded"]
        assert [(item["fault"],item["status"],item["original_intact"]) for item in row["interruptions"]]==[
            ("enospc",1,True),("ebusy",1,True),("kill",-9,True)]
    for file in ("calibration.sha256","frozen.sha256","observed.sha256"):
        for line in (HERE/file).read_text().splitlines():
            digest,path=line.split("  ")
            assert hashlib.sha256((HERE/path).read_bytes()).hexdigest()==digest
    result=subprocess.check_output([sys.executable,"-B","assess.py"],cwd=HERE)
    assert json.loads(result)==json.loads((HERE/"assessment.json").read_text())


def test_freeze_invalidates_a_previous_review_but_not_the_recorded_decisions(cli, project):
    """An earlier export succeeded. The same export after freeze needs a new review."""
    from test_assignment import BRIEF
    from test_first_run import set_up
    from test_freeze_check import RED, draft

    set_up(cli, project)
    draft(project, {"accept-label.sh": RED})
    session = ("--session", "owner")
    assert cli(project, "begin", "t1", *session, "--lane", "fast")[0] == 0
    args = ("assignment", "t1", *session)
    for attempt in range(2):
        code, row, _ = cli(project, *args, "--record", stdin=json.dumps(BRIEF))
        assert code == 0 and row["recorded"]
        code, doc, _ = cli(project, *args, "--export")
        assert code == 0 and doc["brief"] == BRIEF
        if attempt:
            break
        assert cli(project, "freeze", "t1", "--before-build")[0] == 0
        code, row, _ = cli(project, *args, "--export")
        assert code == 1 and row["error"]["code"] == "stale_assignment"
        view = cli(project, *args)[1]
        assert view["local_stale"] and view["local"]["brief"] == BRIEF
        assert view["revision"] == doc["revision"]
