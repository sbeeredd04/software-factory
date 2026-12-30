"""Post hoc diagnostic. Count matching handoffs independently of historical ones."""
import json
from assess import PHASES, load, snapshot


def classify(briefs, invalid):
    matches = [b for b in briefs if b["matches"] is True and b["changed_files"] == 0]
    if invalid or any(b["matches"] is None for b in briefs):
        return "unknown"
    if not briefs:
        return "absent"
    if not matches:
        return "no_match"
    return "one_match" if len(matches) == 1 else "multiple_matches"


def audit():
    facts = load("exchange.json")
    frozen = load("assessment.json")["arms"]
    scores = load("results.json")
    arms = {}
    for arm in ("prior", "candidate"):
        rows = arms[arm] = {}
        for phase in PHASES:
            live = facts["phases"][phase][arm]
            rec = load(f"records/{phase}-{arm}.json")
            files = snapshot(rec["snapshots"][live["revision"]])
            docs = {name:json.loads(value) for name,value in files.items()
                    if name.startswith("sstack-handoffs/") and name.endswith(".json")}
            assert len(docs) == len(live["briefs"]) + live["invalid"]
            findings = []
            for name, doc in docs.items():
                rev = doc["revision"]
                refs = [ref for ref in live["briefs"] if ref["revision"] == rev]
                assert len(refs) == 1
                src = next((r["snapshots"][rev] for p in PHASES
                            if rev in (r := load(f"records/{p}-{arm}.json"))["snapshots"]), None)
                row = dict(name=name, matches=refs[0]["matches"], sampled=bool(src))
                if src:
                    earlier = snapshot(src)
                    row["changed"] = sorted(k for k in set(earlier) | set(files)
                                            if earlier.get(k) != files.get(k) and k != name)
                    row["services_at_reference"] = len(scores["scores"][src]["reports"])
                    if row["matches"]:
                        assert not row["changed"]
                findings.append(row)
            rows[phase] = dict(frozen=frozen[arm][phase]["brief_current"],
                               reference_status=classify(live["briefs"],live["invalid"]),
                               handoffs=findings)
    return dict(schema=1, arms=arms)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
