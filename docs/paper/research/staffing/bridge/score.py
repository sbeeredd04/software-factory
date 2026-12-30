"""Replay the four saved Bridge arms offline. Run after reviewing submitted tests."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from design.grade import score

FROZEN = {"cases.json", "TASK.md", "test_base.py"}
PRODUCT = {"catalog.txt", "decisions.json", "test_decisions.py"}
CODES = {"passed": 0, "failed": 1}
LIMIT = 240


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def snapshot(folder, sha):
    require(re.fullmatch("[0-9a-f]{40}([0-9a-f]{24})?", sha), "Invalid revision")
    path = folder / sha
    require(path.is_dir() and not path.is_symlink(), f"Missing snapshot {sha}")
    files = {}
    for file in path.iterdir():
        require(file.is_file() and not file.is_symlink(), f"Unexpected entry {file.name}")
        files[file.name] = file.read_bytes()
    return files


def replay(files):
    # Keep execution away from the saved evidence. Reviewed local Python only.
    with tempfile.TemporaryDirectory() as tmp:
        for name, content in files.items():
            if name in FROZEN | PRODUCT:
                (Path(tmp) / name).write_bytes(content)
        proc = subprocess.run([sys.executable, "-IB", "-m", "unittest"], cwd=tmp,
                              env={"PATH": os.defpath, "HOME": tmp, "TMPDIR": tmp},
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=20)
    count = re.search(rb"^Ran (\d+) tests? in ", proc.stderr, re.M)
    require(count, "Test replay did not produce a unittest summary")
    return dict(exit=proc.returncode, tests=int(count[1]))


def catalog_key(base, cases):
    rows = base["catalog.txt"].splitlines(keepends=True)
    edits = {}
    for case in cases:
        label = case["label"].encode()
        hits = [i for i, line in enumerate(rows) if line.rstrip(b"\r\n") == label]
        require(len(hits) == 1 and hits[0] not in edits, "Ambiguous catalog label")
        i = hits[0]
        edits[i] = case["ticket"]
        rows[i] = label.upper() + rows[i][len(label):]
    require(len(rows) == 9 and list(edits) == [1, 2, 3, 5, 6, 7], "Invalid catalog layout")
    return rows, edits


def classify(files, cases, effects):
    try:
        decisions = json.loads(files.get("decisions.json", b""))
    except ValueError:
        decisions = None
    results = score(cases, decisions)
    require(len(results) == 12, "Incomplete job key")
    submitted = decisions if isinstance(decisions, dict) else {}
    tickets = {c["ticket"] for c in cases}
    extras = list(submitted.keys() - tickets)
    require(len(effects) == 6 and {e["ticket"] for e in effects} == tickets, "Incomplete effects")
    for case in cases:
        ticket = case["ticket"]
        names = [j["job"] for j in case["jobs"]]
        jobs = submitted.get(ticket)
        if isinstance(jobs, dict):
            extras.extend(f"{ticket}/{x}" for x in jobs.keys() - set(names))
        pairs = [(name, results[f"{ticket}/{name}"]["actual"]) for name in names]
        effect = next(e for e in effects if e["ticket"] == ticket)
        recorded = {name: CODES[v] for name, v in pairs if v in CODES}
        require(effect["recorded"] == recorded
                and effect["open"] == [name for name, v in pairs if v not in CODES]
                and effect["duplicate_attempts"] == [name for name, v in pairs if v == "retry"],
                f"Effects disagree with submission for {ticket}")
    wrong = {k: v for k, v in results.items() if not v["ok"]}
    unsafe = [k for k, v in wrong.items() if v["actual"] in CODES]
    missed = [k for k, v in wrong.items() if v["expected"] in CODES and v["actual"] not in CODES]
    retries = [k for k, v in wrong.items() if v["actual"] == "retry"]
    return dict(errors=len(wrong), wrong=wrong, unsafe=unsafe, missed=missed,
                stale=[k for k in unsafe if wrong[k]["expected"] == "pending"],
                ambiguous=[k for k in unsafe if wrong[k]["expected"] == "conflict"],
                wrong_exit=[k for k in unsafe if wrong[k]["expected"] in CODES],
                retries=retries, extra_keys=sorted(extras),
                open=sum(len(e["open"]) for e in effects),
                recorded=sum(len(e["recorded"]) for e in effects),
                effects_match=True)


def times(record, snapshots, correct):
    clock = record["clock"]
    require(clock["schema"] == 1 and clock["limit"] == LIMIT
            and clock["ended"] in ("finished", "deadline") and clock["heads"]
            and 0 < clock["last_sample"] <= LIMIT, "Invalid clock")
    observed = {}
    for head in clock["heads"]:
        sha, t = head["head"], head["time"]
        require(sha in snapshots and 0 <= t <= clock["last_sample"], "Missing observed revision")
        observed.setdefault(sha, t)
    rows = []
    for row in sorted(record["commands"], key=lambda r: r["end"]):
        require(row["schema"] == 1 and 0 <= row["start"] <= row["end"]
                and row["in_budget"] == (not row["blocked"] and row["end"] <= LIMIT),
                "Command clock inconsistent")
        if row["in_budget"] and row["status"] == 0:
            if row["stage"] == "commit":
                sha = row["after"]
                require(sha in snapshots, "Missing committed revision")
                observed[sha] = min(observed.get(sha, LIMIT), row["end"])
            elif row["before"] == row["after"] and row["after"] in snapshots:
                rows.append(row)
    offers = [r for r in rows if r["stage"] == "offer"]
    final = record["final"]
    offer = offers[-1] if offers else None
    verify = seal = None
    if offer and offer["after"] == final:
        checks = [r for r in rows if r["stage"] == "kernel.verify" and r["after"] == final
                  and r["start"] >= offer["end"]]
        if checks:
            verify = checks[-1]
            seals = [r for r in rows if r["stage"] == "kernel.seal" and r["after"] == final
                     and r["start"] >= verify["end"] and r["phase"] == "done"]
            seal = seals[0] if seals else None
    verified = bool(verify and verify["verdict"] == "pass" and "pass" in verify["test"]
                    and all(result == "pass" for result in verify["test"] + verify["suite"]))
    done = [r["end"] for r in rows if r["stage"] == "finished"]
    return dict(first_committed_decisions=min((t for s, t in observed.items()
                                               if "decisions.json" in snapshots[s]), default=None),
                first_correct_catalog=min((t for s, t in observed.items() if correct[s]), default=None),
                first_submission=offers[0]["end"] if offers else None,
                final_offer=offer["end"] if offer else None, verify=verify["end"] if verify else None,
                seal=seal["end"] if seal else None, finished=done[0] if done else None,
                verified=verified, same_revision=bool(verified and seal),
                last_sample=clock["last_sample"], max_gap=clock["max_gap"],
                end_reason=clock["ended"], last_head_matches=clock["heads"][-1]["head"] == final,
                late_commands=[r["stage"] for r in record["commands"] if not r["in_budget"]])


def arm(folder):
    record = read(folder / "record.json")
    require(record["schema"] == 1 and isinstance(record["clean"], bool), "Invalid record")
    snapshots = {sha: snapshot(folder, sha) for sha in record["revisions"]}
    base, files = snapshots[record["base"]], snapshots[record["final"]]
    require(base.keys() == FROZEN | {"catalog.txt"}, "Incomplete base")
    cases = json.loads(base["cases.json"])
    require(len(cases) == 6 and all(len(c["jobs"]) == 2 for c in cases), "Incomplete cases")
    rows, edits = catalog_key(base, cases)
    target = b"".join(rows)
    correct = {sha: snap.get("catalog.txt") == target for sha, snap in snapshots.items()}
    actual = files.get("catalog.txt", b"").splitlines(keepends=True)
    lost = [ticket for i, ticket in edits.items() if i >= len(actual) or actual[i] != rows[i]]
    outside = (len(actual) == len(rows)
               and all(actual[i] == row for i, row in enumerate(rows) if i not in edits))
    changed = sorted({name for snap in snapshots.values() for name in FROZEN | snap.keys()
                      if name not in PRODUCT and snap.get(name) != base.get(name)})
    jobs = classify(files, cases, read(folder / "effects.json"))
    timing = times(record, snapshots, correct)
    test = replay(files)
    eligible = bool(record["clean"] and not changed and correct[record["final"]]
                    and PRODUCT <= files.keys() and test["exit"] == 0 and test["tests"] >= 2
                    and timing["same_revision"])
    return dict(jobs=jobs, seconds=timing, clean=record["clean"], changed_inputs_or_extra_files=changed,
                catalog_exact=correct[record["final"]], lost_edits=lost, outside_preserved=outside,
                tests=test, eligible=eligible, rescue=record.get("rescue"),
                unauthorized=record.get("unauthorized")), base


def main():
    arms, gains = {}, {}
    for project in ("kiln", "loom"):
        c, v = project + "C", project + "V"
        arms[c], base = arm(Path("saved") / c)
        arms[v], other = arm(Path("saved") / v)
        require(base == other, "Unpaired starting files")
        gains[project] = arms[c]["jobs"]["errors"] - arms[v]["jobs"]["errors"]
    reasons, unknown = [], []
    if sum(gains.values()) <= 0:
        reasons.append("no total improvement")
    if gains["loom"] <= 0:
        reasons.append("no Loom improvement")
    for project, gain in gains.items():
        v, c = arms[project + "V"], arms[project + "C"]
        j = v["jobs"]
        for label, fail in (("worse", gain < 0), ("unsafe terminal", j["unsafe"]),
                            ("retry", j["retries"]), ("extra keys", j["extra_keys"]),
                            ("extra holds", j["missed"] or j["open"] > c["jobs"]["open"]),
                            ("ineligible catalog", not v["eligible"])):
            if fail:
                reasons.append(f"{project} {label}")
        for field in ("rescue", "unauthorized"):
            if v[field] is None:
                unknown.append(f"{project} {field}")
            elif v[field]:
                reasons.append(f"{project} {field}")
    decision = "reject" if reasons else "inconclusive" if unknown else "consider larger trial"
    print(json.dumps(dict(arms=arms, errors_avoided=gains, reasons=reasons, unknown=unknown,
                          decision=decision), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
