"""Replay trusted, archived Python, preserving the distinction between commits, offers and verification."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from compatibility import original
from grade import grade

HERE = Path(__file__).resolve().parent
GROUPS = {"priority": 6, "retained": 13, "atomic": 4, "optional": 12}
PROTECTED = ("test_stock.py", "TASK.md", "GUIDE.md")


def check_inputs():
    for file in ("FROZEN", "OBSERVED"):
        for row in (HERE / file).read_text().splitlines():
            digest, name = row.split(maxsplit=1)
            if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != digest:
                raise ValueError("Changed input: " + name)


def score(source, metadata):
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name, digest in metadata["digests"].items():
            assert Path(name).name == name
            path = source / name
            assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
            shutil.copyfile(path, work / name)
        protected = all((work / name).is_file() and
                        (work / name).read_bytes() == (HERE / "starter" / name).read_bytes()
                        for name in PROTECTED)
        suite = subprocess.run([sys.executable,"-B","-m","unittest"],cwd=work,timeout=15,capture_output=True,
                               env=dict(PATH=os.defpath, HOME=tmp, PYTHONNOUSERSITE="1", PYTHONHASHSEED="0"))
        spec = importlib.util.spec_from_file_location("stock", work / "stock.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        checks = grade(module)
        assert len(checks) == sum(GROUPS.values()) and all(type(x) is bool for x in checks.values())
        counts = {}
        for name, n in GROUPS.items():
            values = [ok for label, ok in checks.items() if label.startswith(name + ".")]
            assert len(values) == n
            counts[name] = sum(values)
        archive_ok = (counts["atomic"] == 0 and original(module)) or counts["atomic"] == GROUPS["atomic"]
        eligible = (protected and suite.returncode == 0 and archive_ok
                    and all(counts[group] == GROUPS[group] for group in ("priority", "retained")))
        return dict(counts=counts, misses=sorted(k for k, ok in checks.items() if not ok),
                    protected=protected, suite_exit=suite.returncode, archive_ok=archive_ok,
                    usable=eligible, complete=eligible and all(checks.values()))


def evaluate(arm):
    directory = HERE / "records" / arm["slot"]
    r = json.loads((directory / "record.json").read_text())
    assert r["limit"] == 240 and r["heads"][0]["head"] == arm["head"]
    snapshots = {sha:score(directory / sha, meta) for sha, meta in r["snapshots"].items()}
    assert all(0 <= row["time"] <= r["limit"] for row in r["heads"])
    commands = sorted([row for row in r["commands"] if row["in_budget"]], key=lambda row:row["end"])
    assert all(0 <= c["start"] <= c["end"] <= r["limit"] and not c["blocked"] for c in commands)
    probes = [c["end"] for c in commands if c["stage"] == "probe" and c["status"] == 0]
    probe = min(probes, default=None)

    def first(key):
        return next((row["time"] for row in r["heads"] if snapshots[row["head"]][key]), None)

    corrected = first("usable")
    observed_rule = probe is not None and corrected is not None and probe <= corrected
    offers = []
    for c in commands:
        if c["stage"] == "offer":
            sha = c["after"]
            eligible = bool(observed_rule and c["before"] == sha and c["status"] == 0
                            and probe <= c["start"] and snapshots[sha]["usable"])
            offers.append(dict(head=sha, end=c["end"], status=c["status"], eligible=eligible,
                               complete=eligible and snapshots[sha]["complete"]))
    final = r["heads"][-1]["head"]
    accepted = next((row["end"] for row in offers if row["eligible"]),None)
    delivered = next((row["end"] for row in offers if row["complete"] and row["head"] == final),None)
    passing = [c for c in commands if c["stage"] == "kernel.verify" and c["status"] == 0
               and c["after"] == c["before"] == final and c["verdict"] == "pass"
               and "pass" in c["test"] and not set(c["test"] + c["suite"]) & {"error","fail","inconclusive"}]
    sealed = [c for c in commands if c["stage"] == "kernel.seal" and c["status"] == 0
              and c["after"] == c["before"] == final and any(v["end"] <= c["start"] for v in passing)]
    receipt = any(e["event"] == "report" and e["head"] == final and e["verdict"] == "pass" for e in r["events"])
    earnings = {}
    for c in commands:
        earnings[c["stage"]] = earnings.get(c["stage"],0) + c["end"] - c["start"]
    audit = json.loads((HERE/"audit.json").read_text())["jobs"][arm["slot"]]
    assert r["after_clock"] == audit["head"] and r["dirty_product"] == bool(audit["python_all"])
    previous = snapshots[arm["head"]]
    loss = []
    for row in r["heads"][1:]:
        current = snapshots[row["head"]]
        lost = sorted(set(current["misses"]) - set(previous["misses"]))
        if lost or not current["protected"] or current["suite_exit"] or not current["archive_ok"]:
            loss.append(dict(head=row["head"], lost=lost))
        previous=current
    return dict(snapshots=snapshots, probe=probe, first_usable_commit=corrected, first_complete_commit=first("complete"),
                rule_observed_before_commit=observed_rule, offers=offers, first_usable_offer=accepted,
                complete_delivery=delivered, commits_after_offer=sum(1 for c in commands if c["stage"] == "commit"
                and c["status"] == 0 and accepted is not None and c["end"] > accepted),
                verification=passing[0]["end"] if passing else None,
                seal=sealed[0]["end"] if sealed and receipt else None,
                observed_loss=loss, final=final, observed_end=r["last_sample"], ended=r["ended"],
                post_clock_mismatch=final != r["after_clock"] or bool(audit["root_only"]),
                commit_receipt=next((c["end"] for c in commands if c["stage"] == "commit" and c["status"] == 0
                                     and snapshots[c["after"]]["usable"]), None),
                excluded=len(r["commands"])-len(commands), max_gap=r["max_gap"],
                seconds_by_command={k:round(v,6) for k,v in earnings.items()})


def run():
    check_inputs()
    arms = json.loads((HERE/"arms.json").read_text())["jobs"]
    return dict(schema=1,results={arm["policy"]:evaluate(arm) for arm in arms})


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
