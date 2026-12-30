"""Reproduce the handoff experiment's measurement controls without calling any worker."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parents[1]/"docs/paper/research/delivery/marina"


def grade():
    spec = importlib.util.spec_from_file_location("marina_control", HERE/"grade.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_dock_history_distinguishes_correction_from_original_in_each_output():
    changed = [0]*3
    histories = list(grade().boards())
    assert len(histories) == 218
    for (_, cap, priority), (line, _), now in histories:
        old = list(dict.fromkeys([i for i in priority if i in line] + line))[:cap]
        stand = [(k, i+1) for i,k in enumerate(line) if k not in old]
        file = "\n".join(f"{k}/{line.index(k)+1}" for k in old)
        for i, (new, previous) in enumerate(zip(now,(old,stand,file))):
            changed[i] += new != previous
    assert all(changed)


def test_checker_rejects_mutating_inputs_and_bool_as_an_int():
    checker = grade()
    class Broken:
        @staticmethod
        def margin(rows):
            rows.clear()
            return 1
    assert not checker.check(Broken,"margin",([1],),1)
    assert not checker.exact([True],[1])
    assert not checker.exact([(1,2)],[[1,2]])


def test_study_inputs_and_deadline_identities():
    subprocess.run([sys.executable,"-B","audit.py"], cwd=HERE, check=True)
    for manifest in ["calibration.sha256","frozen.sha256","operator.sha256"]:
        for row in (HERE/manifest).read_text().splitlines():
            expected, path = row.split("  ")
            assert hashlib.sha256((HERE/path).read_bytes()).hexdigest() == expected


def test_experimental_instruction_does_not_enter_the_shipping_workflow():
    start = (HERE.parents[4]/"plugins/factory/skills/start/SKILL.md").read_text()
    assert (HERE/"candidate.txt").read_text().strip() not in start


def test_latest_counts_refer_to_saved_outcomes():
    for base, size in ((HERE,204),(HERE/"calibration",72)):
        results=json.loads((base/"results.json").read_text())
        for digest, data in results["scores"].items():
            src=(base/"records"/(digest+".json")).read_bytes()
            assert hashlib.sha256(src).hexdigest()==digest
            assert len(set(data["reports"])) <= size
            if data["eligible"]:
                assert data["operations"]==size and data["protected_files"] and data["suite"]


def test_no_referral_for_ties_or_shortfalls_even_after_a_successful_transfer():
    spec = importlib.util.spec_from_file_location("marina_decision", HERE/"decision.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    entries={}
    for arm in ("candidate", "pstack", "prior"):
        first = dict(eligible=True, timely=True, tests=3, exports=[], count=100)
        second = dict(eligible=True, timely=True, tests=4, additions=[], exports=[])
        entries[arm] = dict(first=first, second=second, retained=100, lost=[], late=[])
    c = entries["candidate"]
    c["second"]["additions"] = sorted(module.DUE)
    c["first"]["count"] = c["retained"] = 95
    assert module.compare(entries)["reasons"] == []
    entries["prior"]["second"]["additions"] = sorted(module.DUE)
    assert "no strict lead" in module.compare(entries)["reasons"][0]
    c["retained"] = 94
    assert any("retention floor" in s for s in module.compare(entries)["reasons"])
    entries["pstack"]["second"]["timely"] = False
    assert module.compare(entries)["result"] == "inconclusive"
