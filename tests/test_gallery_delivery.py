"""Check the Gallery study without running agent code or archived submissions."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1] / "docs/paper/research/delivery/gallery"


def local(program):
    subprocess.run([sys.executable, "-B", "-c", program], cwd=HERE, check=True)


def test_gallery_exact_and_immutable():
    local("""
import grade
class Example:
    def changed(x):
        x.reverse()
        return 1
assert not grade.passed(Example, "changed", ([1,2],), 1)
assert not grade.exact([False], [0])
assert not grade.exact([(2,)], [[2]])
""")


def test_gallery_order_correction_has_witnesses():
    local("""
from grade import gallery_cases
new = list(gallery_cases())
old = list(gallery_cases(False))
assert len(new)==len(old)==1760
assert all(x[:2]==y[:2] for x,y in zip(old,new))
assert [sum(a[2][i]!=b[2][i] for a,b in zip(old,new)) for i in range(3)]==[138]*3
assert any(card==[("red","a",11),("red","b",10),("blue","c",12)]
           for args,_,(card,tags,boxes) in new)
""")


def test_gallery_inventory():
    local("""
from pathlib import Path
from collections import Counter
import welcome_oracle, exhibit_oracle, desk_oracle
seen=set()
size=0
request=Path("request.md").read_text()
for module in (welcome_oracle,exhibit_oracle,desk_oracle):
    counts=Counter(k for k,_,_ in module.cases())
    assert min(counts.values())>=18 and not seen.intersection(counts)
    assert all(k in request for k in counts)
    seen.update(counts)
    size+=sum(counts.values())
assert len(seen)==208 and size==4160
""")


def test_gallery_reset_cannot_see_later_work_or_count_an_exchange():
    local("""
from fork import first_useful, prefix
from assess import compare
trace=[{}, {}, {"head":"bad"}, {"head":"note"}, {"head":"a"}, {"head":"b"}, {"final":"b"}]
def score(k):
    return dict(eligible=k!="bad",reports=[] if k=="note" else [k])
idx=first_useful(dict(trace=trace),score)
assert idx==4
checkpoint=prefix(trace,idx)
assert checkpoint[-1]["final"]=="a" and trace[-1]["final"]=="b"
assert not any(p.get("head")=="b" for p in checkpoint)
assert compare(score("a"),score("b"))==dict(retained=0,lost=["a"],late=["b"])
try:
    first_useful(dict(trace=trace),lambda k:score("note"))
except ValueError:
    pass
else:
    raise AssertionError("documentation alone triggered a useful checkpoint")
""")


def test_gallery_materials_and_outcomes():
    for name in ("calibration.sha256","frozen.sha256","observed.sha256"):
        for line in (HERE / name).read_text().splitlines():
            digest, path = line.split("  ")
            assert hashlib.sha256((HERE / path).read_bytes()).hexdigest() == digest
    data = subprocess.check_output([sys.executable, "-B", "assess.py"], cwd=HERE)
    assert json.loads(data) == json.loads((HERE / "assessment.json").read_text())
