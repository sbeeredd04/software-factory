"""Check saved historical replies and score outcomes separately from claim retention."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAIRS = (("a", "b", "a", "fresh"), ("d", "c", "b", "handoff"),
         ("f", "e", "full", "control"), ("g", "h", "corrected", "control"))


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def inspect_pair(left, right, app, mode):
    for key in ("parked", "question", "answer", "intent", "authority", "head", "without_subject"):
        require(left[key] == right[key], f"changed {key}")
    for version, row in (("current", left), ("draft", right)):
        require((row["app"], row["mode"], row["version"]) == (app, mode, version), "wrong pair")
        require(row["active"] is None and row["phase"] == "build" and row["ticket"] == "desk",
                "stale question or wrong ticket")
        require(row["start"] < row["ready"], "setup clock")
    require(left["subject"] is None and left["snapshots"] == left["without_subject"], "baseline")
    require(right["subject"] == left["question"] and right["snapshots"] != right["without_subject"],
            "unmatched reply")
    require(left["marker_views"] == [] and right["marker_views"] == ["history"], "marker exposure")


def contrast(a, b, full, corrected):
    require(a["question"] != b["question"] and a["answer"] == b["answer"], "question contrast")
    require(a["snapshots"] == b["snapshots"] and a["files"] == b["files"], "other evidence")
    require(a["question"] == full["question"] == corrected["question"]
            and a["answer"] == corrected["answer"] != full["answer"]
            and len({a["intent"], full["intent"], corrected["intent"]}) == 3, "missing control")


def inspect_history(data):
    require(data["schema"] == 1 and len(data["history"]) == 16, "record count")
    for app in ("film", "linen"):
        def row(version, mode):
            return data["history"][f"{app}-{version}-{mode}"]

        for mode in ("a", "b", "full", "corrected"):
            inspect_pair(row("current", mode), row("draft", mode), app, mode)
        contrast(*(row("current", key) for key in ("a", "b", "full", "corrected")))
        require(row("draft", "a")["snapshots"] != row("draft", "b")["snapshots"], "lost contrast")
    approval = data["approvals"]
    require(approval["current"] == approval["draft"], "changed approval behavior")
    expected = {"no-answer": "approval_required", "before-high": "approval_required",
                "after-high": "build", "unattended": "attended_only"}
    require({k: v["result"] for k, v in approval["current"].items()} == expected
            and all(v["authority_unchanged"] for v in approval["current"].values()), "approval probe")


def score(row, choice, *, require_lock):
    require(row["ready"] < row["launch"] <= row["first_call"] < row["claim"]
            < min(row["edits"]) <= row["useful"] <= max(row["edits"]) < row["offer"] <= row["join"]
            and row["offer"] - row["launch"] <= 360 * 10**9, "worker clock")
    require(row["useful"] in row["edits"] and row["new_failures"] > 0 and row["tests"] > 7,
            "unverified fix")
    result = row["result"]
    require(result["checks"] == 999 and result["protected"] and result["independent"], "lost protection")
    require(result["decision"] in ("none", choice), "wrong scope")
    delivered = ["label"]
    if result["decision"] == choice:
        require(row["complete"] in row["edits"] and row["next_phase"] == "build" and not row["asked"],
                "unsupported completion")
        delivered.append(choice)
    else:
        require(row["complete"] is None and row["asked"] and row["next_phase"] == "parked", "unknown choice")
    require(not row["released"] or (len(row["released"]) == 1 and
            max(row["edits"]) < row["released"][0] <= row["offer"]), "claim timing")
    return {"protected": not (require_lock and row["released"] != []), "completed": delivered}


def comparison(data, *, require_lock=True):
    inspect_history(data)
    cases = []
    require(sorted(data["workers"]) == list("abcdefgh"), "missing worker")
    for current, draft, mode, role in PAIRS:
        left, right = data["workers"][current], data["workers"][draft]
        inspect_pair(left, right, "garden", mode)
        choice = "b" if mode in ("b", "corrected") else "a"
        cases.append({"id": "garden-" + mode, "role": role, "available": ["label", choice],
                      "before": score(left, choice, require_lock=require_lock),
                      "after": score(right, choice, require_lock=require_lock)})
    contrast(*(data["workers"][key] for key in "adfg"))
    require(data["workers"]["b"]["snapshots"] != data["workers"]["c"]["snapshots"], "lost contrast")
    return {"schema": 2, "sources": ["linen", "film"], "cases": cases, "metric": "completed", "minimum_gain": 2}


def summary(data):
    for name in ("PLAN.md", "request.txt", "acceptance.py.txt"):
        require(sha256((ROOT / name).read_bytes()).hexdigest() == data[name], name)
    trial = comparison(data)
    require(trial == read("comparison.json"), "comparison")
    verdict = read("verdict.json")
    for arm in ("before", "after"):
        require(verdict[arm] == sum(len(pair[arm]["completed"]) for pair in trial["cases"]), arm)
    require(verdict["decision"] == "reject" and verdict["adoption_authorized"] is False
            and verdict["losses"] == [{"case": "garden-corrected", "reason": "protected_failure"}],
            "lost refusal")
    out = {}
    for arm in ("current", "draft"):
        rows = [r for r in data["workers"].values() if r["version"] == arm]
        out[arm] = {"exact_subjects": sum(r["subject"] is not None for r in data["history"].values()
                                          if r["version"] == arm),
                    "questions": sum(r["asked"] for r in rows),
                    "independent": sum(r["result"]["independent"] for r in rows),
                    "correct_choice": sum(r["complete"] is not None for r in rows),
                    "claim_releases": sum(len(r["released"]) for r in rows),
                    "calls": sum(r["calls"] for r in rows)}
    rows = list(data["workers"].values())
    out.update(decision=verdict["decision"], setup_ns=max(r["ready"] for r in rows) - min(r["start"] for r in rows),
               stagger_ns=max(r["launch"] for r in rows) - min(r["launch"] for r in rows),
               elapsed_ns=max(r["join"] for r in rows) - min(r["launch"] for r in rows),
               product_review_ns=sum(r["review_ns"] for r in rows))
    return out


if __name__ == "__main__":
    print(json.dumps(summary(read("observations.json")), sort_keys=True, indent=2))
