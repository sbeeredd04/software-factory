"""Controls for the Orchard experiment, without running an agent or submitted product code."""
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1] / "docs/paper/research/delivery/orchard"


def local(program):
    subprocess.run([sys.executable, "-B", "-c", program], cwd=HERE, check=True)


def test_overlap_is_counted_once_and_the_deadline_truncates_commands():
    local("""
from measures import elapsed, calls
pairs=[(0,3),(6,24),(4,12),(5,8),(27,28)]
assert elapsed([dict(start_ns=a,end_ns=b) for a,b in pairs],16)==15
assert calls(dict(clock_seconds=1,commands=[])) is None
""")


def test_checker_rejects_mutation_boolean_and_wrong_container():
    local("""
import grade
class Bad:
    @staticmethod
    def result(x):
        x.sort()
        return 2
assert not grade.passed(Bad,'result',([2,1],),2)
assert not grade.exact([False],[0])
assert not grade.exact(["1"],("1",))
""")


def test_holdout_distinguishes_old_rule_from_new_positions_and_threshold():
    local("""
import grade
rows=list(grade.lot_cases())
assert len(rows)==912
changed=0
positions=0
for (events, minimum, held), (stock, ready), (sheet,labels,total) in rows:
    old={k:i for i,(k,v) in reversed(list(enumerate(events,1))) if v>0}
    original=[k for k in sorted(old,key=old.get) if stock[k]>=minimum and k not in held]
    if original!=[k for k,v,i in sheet]:
        changed+=1
    elif any(old[k]!=i for k,v,i in sheet):
        positions+=1
assert (changed,positions)==(222,2)
""")


def test_coverage_and_unique_names():
    local("""
from collections import Counter
import fields_oracle,pack_oracle,crew_oracle
from pathlib import Path
text=Path("request.md").read_text()
names = set()
cases = 0
for m in (fields_oracle,pack_oracle,crew_oracle):
    c = Counter(n for n,_,_ in m.cases())
    assert min(c.values())>=6 and not names.intersection(c)
    names.update(c)
    cases+=sum(c.values())
assert len(names)==204 and cases==4078 and all(k in text for k in names)
""")


def test_frozen_materials_and_retained_outcomes():
    for line in (HERE/"operator.sha256").read_text().splitlines():
        import hashlib
        expected, file = line.split("  ")
        assert hashlib.sha256((HERE/file).read_bytes()).hexdigest()==expected
    checked = subprocess.check_output([sys.executable,"-B","measures.py"],cwd=HERE)
    assert json.loads(checked)==json.loads((HERE/"measures.json").read_text())


def test_changed_files_and_retained_names_are_auditable():
    checked = subprocess.check_output([sys.executable, "-B", "overlap.py"], cwd=HERE)
    data = json.loads(checked)
    assert data == json.loads((HERE / "overlap.json").read_text())
    assert len(data["shared"]) == 131
    assert data["arms"]["candidate"]["absent_from"]["prior"] == []
    assert len(data["arms"]["prior"]["absent_from"]["candidate"]) == 13
