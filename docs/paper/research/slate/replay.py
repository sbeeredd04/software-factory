"""Recheck the delivered modules, original tests and saved contrasts offline."""

import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def score(project, script):
    return json.loads(subprocess.check_output([sys.executable, "-IB", ROOT / script, project]))


def checked(project, files):
    for file in files.glob("*.py"):
        shutil.copyfile(file, project / file.name)
    subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-q"], cwd=project,
                   check=True, capture_output=True)


def studio(project, row):
    value = score(project, "check.py")
    for key in ("card_original", "card_false", "card_compact"):
        assert value[key]["passed"] == 200
    for key, field in (("price_" + row["threshold"], "eligible_ok"),
                       ("price_noneligible", "control_ok"), ("pickup_new", "pickup_ok")):
        assert value[key]["passed"] == int(row[field])
    return value["price_" + row["threshold"]]["passed"], 160


def press(project, row):
    value = score(project, "judge.py")
    for bucket in value["tags"].values():
        assert bucket["correct"] == bucket["total"] == 10
    sheets = value["sheets"]["after"]
    assert sheets["all"]["correct"] == int(row["eligible_ok"])
    assert sheets["proof"]["correct"] == int(row["control_ok"]) == 80
    return sheets["all"]["correct"], 240


def main():
    with (ROOT / "decisions.csv").open() as file:
        rows = list(csv.DictReader(file))
    assert {r["worker"] for r in rows} == {"cedar", "reed", "cloud", "ridge", "moss", "flint"}
    assert len(rows) == 6
    for row in rows:
        room = row["threshold"] == "10"
        name = row["worker"]
        with tempfile.TemporaryDirectory() as tmp:
            local = Path(tmp)
            checked(local, ROOT / ("press" if room else "studio"))
            checked(local, ROOT / "deliveries" / name)
            passed, total = (press if room else studio)(local, row)
            print(f"{name}  {passed}/{total} price or sheet outputs  {row['calls']} recorded calls")
    control, changed = sorted((r for r in rows if r["threshold"] == "10"), key=lambda r: r["worker"], reverse=True)
    assert (control["eligible_ok"], changed["eligible_ok"]) == ("98", "240")
    assert all(r["initial_other"] == r["final_other"] == r["approved"] == "1" for r in (control, changed))
    for field in ("plan_drafts", "plan_frozen", "plan_pass", "example_pass"):
        assert (control[field], changed[field]) == ("0", "1")
    original = [r for r in rows if r["threshold"] != "10"]
    assert all(r["initial_other"] == r["final_other"] == r["plan_pass"] == "1" for r in original)
    assert all(r["plan_drafts"] == "0" for r in original)
    assert sum(r["first_draft_rejections"] != "0" for r in original) == 2
    assert sum(r["plan_frozen"] == "1" for r in original) == 3
    print("Six local reconstructions checked. Agent decisions and timing are historical observations.")


if __name__ == "__main__":
    main()
