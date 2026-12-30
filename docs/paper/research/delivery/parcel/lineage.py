"""Post hoc handoff audit. Separate live Git checks from replayable source comparisons."""
import json
from pathlib import Path
import subprocess
import sys
from assess import read
sys.path.insert(1, str(Path(__file__).resolve().parent.parent))
from bike.history import inspect

HERE = Path(__file__).resolve().parent


def audit(work=None):
    results = json.loads((HERE/"results.json").read_text())
    output = dict(schema=1, phases={})
    for phase in ("first","second","third"):
        rows = output["phases"][phase] = {}
        for arm in ("prior","candidate","pstack"):
            log = json.loads((HERE/"records"/f"{phase}-{arm}.json").read_text())
            tip = log["trace"][-1]["final"]
            if work:
                live = work/phase/arm
                assert subprocess.check_output(["git","rev-parse","HEAD"], cwd=live/"repo").decode().strip() == tip
                rows[arm] = {"commits": inspect(live)}
            if arm == "pstack":
                continue
            final_key = log["snapshots"][tip]
            files = read(final_key)
            name, = [k for k in files if k.startswith("sstack-handoffs/")]
            doc = json.loads(files[name])
            if work:
                state = json.loads(subprocess.check_output(
                    [work/arm/"bin/sstack", "assignment", doc["ticket"]], cwd=live/"repo"))
                assert state["revision"] == tip
                rows[arm]["portable_tree_matches"] = state["portable_tree_matches"]
                continue
            key = log["snapshots"][doc["revision"]]
            earlier = read(key)
            changed = {k for k in set(earlier) | set(files) if earlier.get(k) != files.get(k)}
            reports = set(results["scores"][final_key]["reports"])
            before = set(results["scores"][key]["reports"])
            rows[arm] = dict(changed=sorted(changed-{name}), extra_reports=sorted(reports-before),
                             referenced=len(before), final=len(reports))
    return output


if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None),
                     sort_keys=True, indent=2))
