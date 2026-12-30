"""Check archived study claims without importing any worker's program."""
import hashlib
import json
from itertools import product

from conftest import REPO


STUDY = REPO / "docs/paper/research/diagnosis"


def read(name):
    return json.loads((STUDY / name).read_text())


def test_repair_assignments_observations_and_preserved_files():
    for name in ("frozen", "amendment", "observed"):
        for row in (STUDY / f"{name}.sha256").read_text().splitlines():
            hash_value, path = row.split("  ", 1)
            assert hashlib.sha256((STUDY / path).read_bytes()).hexdigest() == hash_value
    jobs = read("layout.json")["trials"]
    assert len(jobs) == 16
    assert {(s["product"], s["version"], s["advice"], s["noise"]) for s in jobs.values()} == set(
        product(("first", "second"), ("common", "separate"), (True, False), (True, False))
    )
    assert set(jobs) == set(read("results.json")["trials"]) == set(read("terminal.json")["terminal"])


def test_missing_captures_stay_unknown_and_distinct_from_final_results():
    results = read("results.json")
    for key, trial in results["trials"].items():
        observed = read(f"observed/{key}.json")
        assert trial["terminal"]["accepted"]
        assert trial["missing"] == (key in {"t01", "t03"})
        if trial["missing"]:
            assert not trial["edits"] and not trial["qualified"]
            assert trial["noise"] and not observed["changed"]
            continue
        assert trial["qualified"] and observed["end"] <= 120
        assert observed["changed"][-1]["source"] == read("terminal.json")["terminal"][key]["source"]
        assert [len(edit["restored"]) for edit in trial["edits"]] == ([9, 10] if trial["advice"] else [10])
    for axis in ("advice", "noise"):
        assert results[axis]["complete_pairs"] == results[axis]["ties"] == 6
    assert results["advice"]["upper"] == 1
    assert results["noise"]["upper"] == 0


def test_function_reversions_cover_all_ten_distinct_outcomes():
    rows = read("removals.json")["lost_if_restored"]
    for key, setting in read("layout.json")["trials"].items():
        losses = rows[key].values()
        assert sorted(n for group in losses for n in group) == list(range(1, 11))
        sizes = [1, 9] if setting["version"] == "common" else [1, 3, 3, 3]
        assert sorted(map(len, losses)) == sizes
