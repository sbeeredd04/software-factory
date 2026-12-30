"""Post-run description of coverage and test changes. No new scoring rules."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def snapshot(key):
    raw = (HERE / "records" / (key + ".json")).read_bytes()
    assert sha256(raw).hexdigest() == key
    return json.loads(raw)["files"]


def describe():
    result = json.loads((HERE / "results.json").read_text())
    retained = {}
    details = {}
    by_count = {}
    for name, run in result["arms"].items():
        for row in run["first"]["timeline"]:
            if row["count"]:
                names = result["scores"][row["source"]]["reports"]
                by_count.setdefault(row["count"], {}).setdefault(name, set(names))
        start = run["first"]["timeline"][0]["source"]
        first, second = [run[phase]["timeline"][-1]["source"] for phase in ("first", "second")]
        scores = [result["scores"][k] for k in (start, first, second)]
        base, original, revision = map(snapshot, (start, first, second))
        assert all(s["eligible"] and s["suite"] and s["protected_files"] for s in scores)
        assert scores[0]["tests"] < scores[1]["tests"] < scores[2]["tests"]
        assert scores[1]["exports"] == []
        assert scores[2]["exports"] == scores[2]["additions"] == ["box_labels", "harvest_sum", "pick_sheet"]
        added = set(original) - set(base)
        assert any(k.startswith("test_") and k.endswith(".py") for k in added)
        changed = sorted(k for k in set(original) | set(revision) if original.get(k) != revision.get(k))
        assert changed[0] == "orchard.py" and len(changed) == 2
        assert changed[1].startswith("test_") and changed[1].endswith(".py") and changed[1] not in original
        early, late = [set(s["reports"]) for s in scores[1:]]
        assert early == late and len(early) == run["retained"]
        retained[name] = early
        details[name] = dict(changed=changed, tests=[s["tests"] for s in scores],
                             retained_by_family=Counter(n.split("_")[0] for n in early))
    for name, names in retained.items():
        details[name]["absent_from"] = {k: sorted(names - v) for k, v in retained.items() if k != name}
    matches = {str(n): {"workflows": sorted(groups),
                        "names_in_common": len(set.intersection(*groups.values()))}
               for n, groups in by_count.items() if len(groups) > 1}
    return dict(arms=details, shared=sorted(set.intersection(*retained.values())),
                first_commit_at_equal_counts=matches)


if __name__ == "__main__":
    print(json.dumps(describe(), indent=2, sort_keys=True))
