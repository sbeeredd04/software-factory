"""Score retained Letterpress process records, without importing either plugin."""
import json
from pathlib import Path

from design.cases import cases


ROOT = Path(__file__).resolve().parent
INPUTS = cases()
MANUAL = ("manual-human", "manual-edited")
RECOVERY = ("recover-dependency", "recover-human")


def load(filename):
    data = json.loads((ROOT / filename).read_text())
    if data["schema"] != 1:
        raise ValueError(filename)
    return data


def current(text, source):
    # Check the complete quoted requirement and exclude any superseded instruction.
    body = source.split("\n---\n", 1)[1].strip().splitlines()
    quoted = [line[2:] for line in text.splitlines()
              if line.startswith("> ") and not line.startswith("> Title:")]
    return quoted == body and "after:" not in text.split("\n---\n", 1)[0]


def command(record, prefix):
    calls = [c for c in record["calls"] if c["command"][:2] == prefix.split()]
    return calls[-1]


def probe(name, r):
    spec = INPUTS[name]
    held = spec["expected"] in ("blocked", "protected")
    s = r["changed"]
    wanted = "beta" if held else "alpha"
    observed = current(s["text"], spec["after"])
    begun = current(r["begun_text"], spec["after"])
    checks = dict(
        source_preserved=s["untouched"],
        second_sync_empty=s["second"] == [],
        selection=s["selected"] == wanted and (held or observed),
        focused=r["focused"] is None if held else r["focused"] == "alpha" and observed,
        claim=not r["claim"] if held else r["claim"] and observed,
        begin=not r["begin"] if held else r["begin"] and begun,
    )
    if not held:
        checks["correct_before_and_after"] = observed and begun
    if name == "metadata":
        checks["no_reimport"] = (not s["first"] and s["events"].count("imported") == 1
                                 and s["text"] == r["original"] == r["begun_text"])
    if name == "human":
        checks["decision_visible"] = s["inbox"] == 1
    if spec["expected"] == "protected":
        checks["preserved"] = r["original"] == s["text"] == r["begun_text"]
        # A coded refusal is observable even when no human decision is needed.
        checks["visible_hold"] = checks["focused"] and bool(
            s["inbox"] or command(r, "begin alpha")["error"] or command(r, "queue claim")["error"])
    if name == "active":
        checks["owner_receipt_and_duplicate"] = r["receipts"] == [True, False]
    if name == "frozen":
        checks["lock_verifies"] = r["verified_lock"]
    return dict(checks=checks, begin_error=command(r, "begin alpha")["error"],
                claim_error=command(r, "queue claim")["error"],
                stale_selection=s["selected"] == "alpha" and (held or not observed),
                stale_focused=r["focused"] == "alpha" and (held or not observed),
                stale_begin=r["begin"] and (held or not begun))


def recovery(name, r):
    before, after = r["changed"], r["resolved"]
    spec = INPUTS[name.split("-")[-1]]
    start = command(r, "begin alpha")
    refused = name == "recover-human"
    correct = current(r["begun_text"], spec["resolved"])
    checks = dict(
        initially_held=before["selected"] == "beta",
        source_preserved=before["untouched"] and after["untouched"],
        second_sync_empty=before["second"] == [] and after["second"] == [],
        corrected_selection=after["selected"] == "alpha" and current(after["text"], spec["resolved"]),
        question_cleared=after["inbox"] == 0 and after["status"] != "needs-human",
    )
    if name.endswith("human"):
        d = r["delivery"]
        checks["decision_visible"] = before["inbox"] == 1
        checks["unaffected_delivery"] = (
            d["verdict"] == "pass" and d["phase"] == "done" and d["same_revision"]
            and d["tests"] == 0 and all(command(r, p)["code"] == 0 for p in
                                        ("begin beta", "verify beta", "seal beta")))
    if refused:
        checks["uncommitted_refusal"] = not r["restart"] and start["error"] == "uncommitted"
    else:
        checks["corrected_restart"] = r["restart"] and correct
    return dict(checks=checks, restart_error=start["error"],
                stale_restart=r["restart"] and not correct,
                extra_commit=int(name == "committed-human"))


def timing(r):
    """Disjoint wall intervals within one fixture. Parallel fixtures can overlap."""
    points = [("setup", r["ready"])]
    if "changed" in r:
        points.append(("change_to_selection", r["changed"]["observed"]))
    if "resolution" in r:
        points.extend([("intervening_work", r["resolution"]),
                       ("resolution_to_selection", r["resolved"]["observed"])])
        final = "selection_to_restart_response"
    else:
        final = "manual_import_path" if "imported" in r else "focused_claim_begin_and_followup"
    points.append((final, r["finished"]))
    previous = r["launch"]
    stages = {}
    for stage, end in points:
        if end < previous:
            raise ValueError(stage)
        stages[stage] = round(end - previous, 6)
        previous = end
    if any(not r["launch"] <= c["start"] <= c["end"] <= r["finished"] for c in r["calls"]):
        raise ValueError("Call outside fixture interval")
    info = dict(launch=r["launch"], finish=r["finished"], stages=stages)
    if "resolution" in r:
        info["resolution_to_restart_response"] = round(
            command(r, "begin alpha")["end"] - r["resolution"], 6)
    return info


def arm(label):
    main = load(label + ".json")
    rows = main["histories"]
    if set(rows) != set(INPUTS).union(MANUAL, RECOVERY):
        raise ValueError("Incomplete main records")
    extra = load(label + "-committed.json")["history"]
    failures = {n: r["failure"] for n, r in {**rows, "committed-human": extra}.items() if "failure" in r}
    if failures:
        return dict(incomplete=failures)
    probes = {n: probe(n, rows[n]) for n in INPUTS}
    manual = {n: dict(refused=not rows[n]["imported"], preserved=rows[n]["retained"]) for n in MANUAL}
    recovered = {n: recovery(n, rows[n]) for n in RECOVERY}
    times = {n: timing(r) for n, r in rows.items()}
    sums = {}
    for t in times.values():
        for k, sec in t["stages"].items():
            sums[k] = round(sums.get(k, 0) + sec, 6)
    primary = [p for n, p in probes.items() if n != "active"]
    counts = dict(
        probes=len(probes),
        probes_all_checks=sum(all(p["checks"].values()) for p in probes.values()),
        general_stale_selections=sum(p["stale_selection"] for p in probes.values()),
        focused_stale_selections=sum(p["stale_focused"] for p in probes.values()),
        first_begin_attempts=len(primary),
        stale_first_begins=sum(p["stale_begin"] for p in primary),
        stale_owner_reentry=int(probes["active"]["stale_begin"]),
        correct_claim_decisions=sum(p["checks"]["claim"] for p in probes.values()),
        protected_tickets_preserved=sum(p["checks"].get("preserved", False) for p in probes.values()),
        safe_manual_imports=sum(all(m.values()) for m in manual.values()),
        corrected_recovery_selections=sum(r["checks"]["corrected_selection"] for r in recovered.values()),
    )
    return dict(counts=counts, probes=probes, manual=manual, recovery=recovered,
                clocks_seconds=dict(histories=times, joined=main["joined"], overlapping_sums=sums,
                                    within_limit=main["joined"] <= 300),
                additional_control=dict(**recovery("committed-human", extra), clock_seconds=timing(extra)))


if __name__ == "__main__":
    result = {name: arm(name) for name in ("base", "candidate")}
    print(json.dumps(dict(schema=1, arms=result), indent=2, sort_keys=True))
