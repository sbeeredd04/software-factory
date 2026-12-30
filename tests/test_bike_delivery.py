"""Checks for the three-release Bike study. Never execute a saved agent submission."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

HERE=Path(__file__).resolve().parents[1]/"docs/paper/research/delivery/bike"


def local(program):
    subprocess.run([sys.executable, "-B", "-c", program],cwd=HERE,check=True)


def test_deferred_literal_cannot_be_inferred_from_the_board_examples():
    local("""
from grade import scenarios
new=list(scenarios())
assert len(new)==4344
for args,expected,rows in new:
    assert all('VACANT-7' not in repr(r) for r in rows[:4])
    assert sum(n for _,n,_ in rows[3])==len(rows[0])
def changed(other):
    return [sum(a[2][i]!=b[2][i] for a,b in zip(new,other)) for i in range(5)]
assert changed(list(scenarios(marker='EMPTY')))==[0,0,0,0,2321]
assert changed(list(scenarios(amended=False)))==[288,32,288,32,288]
""")


def test_independent_service_coverage():
    local("""
from collections import Counter
from pathlib import Path
import station_oracle,member_oracle,routes_oracle
text=Path("request.md").read_text()
names=set()
total=0
for m in (station_oracle,member_oracle,routes_oracle):
    seen=Counter(k for k,arg,answer in m.cases())
    assert not names.intersection(seen)
    assert min(seen.values())>=22 and all(k in text for k in seen)
    total+=sum(seen.values())
    names.update(seen)
assert len(names)==60 and total==1690
""")


def test_dispatch_detours_and_tie_policy():
    local("""
from routes_oracle import summaries
data=dict(summaries([("a","b",2),("b","c",2),("a","c",4),("d","a",1),("d","a",0)]))
assert ("a","c",("a","b","c"),2) in data["itineraries"]
assert data["detours"]==(("a","c",0,("a","b","c")),)
assert data["levels"]==((("a","d"),("b",),("c",)),(),())
assert data["changes"][-1]==(4,0,3,0,0)
""")


def test_bike_trusted_controls():
    tested=subprocess.check_output([sys.executable,"-B","controls.py"],cwd=HERE)
    assert json.loads(tested)==json.loads((HERE/"controls.json").read_text())


def test_bike_freeze_and_recomputed_retention():
    for name in ("calibration.sha256","components.sha256","frozen.sha256","diagnostic.sha256","observed.sha256"):
        for line in (HERE/name).read_text().splitlines():
            digest,path=line.split("  ")
            assert hashlib.sha256((HERE/path).read_bytes()).hexdigest()==digest
    output=subprocess.check_output([sys.executable,"-B","assess.py"],cwd=HERE)
    assert json.loads(output)==json.loads((HERE/"assessment.json").read_text())


def test_distinguish_stale_marker_from_missing_printer():
    local("""
from controls import CONTROL
from diagnostic import compare
from pathlib import Path
import sys
import tempfile
with tempfile.TemporaryDirectory() as directory:
    src = Path("repo/bikes.py").read_text() + CONTROL.replace("VACANT-7", "EMPTY")
    Path(directory, "bikes.py").write_text(src)
    sys.path.insert(0, directory)
    import bikes
counts = compare()
assert set(counts["shortest/EMPTY"].values()) == {0}
assert counts["shortest/VACANT-7"]["docket"] == 2321
assert counts["intake/EMPTY"]["docket"] == 288
del bikes.docket
assert all(row["docket"] is None for row in compare().values())
""")


def test_bike_sizing_warnings_are_separate_from_delivery_scores():
    for phase, folder, output in (
        ("first", HERE, "room.json"),
        ("calibration", HERE / "calibration", "pilot-room.json"),
    ):
        result = subprocess.run(
            [sys.executable, "-B", str(HERE.parent / "headroom.py"), phase, str(folder / "results.json")],
            capture_output=True,
        )
        assert result.returncode == 1 and not result.stderr
        assert result.stdout == (HERE / output).read_bytes()
        assert not json.loads(result.stdout)["room_in_every_arm"]


def test_sizing_checks_earlier_saturation_and_rejects_miscount():
    local("""
from pathlib import Path
import json
import sys
sys.path.insert(0, '..')
from headroom import inspect
data = json.loads(Path("results.json").read_text())
for score in data["scores"].values():
    score["operations"] += 1
assert inspect(data, "first")["room_in_every_arm"]
for score in data["scores"].values():
    score["operations"] -= 1
control = data["arms"]["pstack"]["first"]
control["timeline"][-1]["source"] = control["timeline"][-3]["source"]
control["count"] = control["timeline"][-1]["count"] = control["timeline"][-3]["count"]
assert not inspect(data, "first")["room_in_every_arm"]
control["timeline"][1]["count"] += 1
try:
    inspect(data, "first")
except ValueError as error:
    assert "inconsistent score" in str(error)
else:
    raise AssertionError("miscounted snapshot accepted")
""")
