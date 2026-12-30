"""Recount fixed local observations without executing applications or test commands."""
from collections import Counter
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
COMMON = {"tracked", "ignored", "loose", "provisioned", "incorrect"}


def require(ok, where):
    if not ok:
        raise ValueError(f"Inconsistent evidence for {where}")


def checked(row, revision, total, *, supplied=False):
    require(row["head"] == revision and row["provided"] is supplied, revision)
    require(row["errors"] == row["skipped"] == 0 and row["passed"] + row["failed"] == total, revision)
    require(row["code"] == int(row["failed"] > 0), revision)
    if "failed_ids" in row:
        require(len(row["failed_ids"]) == row["failed"], revision)
    return row["code"] == 0


def seconds(ns):
    return round(ns / 1e9, 3)


def recount(data):
    counts = Counter()
    missing, prior, times = [], [], {}
    require(set(data["studies"]) == {"deck", "studio"}, "projects")
    for project, group in sorted(data["studies"].items()):
        cases = group["cases"]
        expected = COMMON | ({"inherited"} if project == "studio" else set())
        require(set(cases) == expected, project)
        require(cases["provisioned"]["test_reference"] == cases["ignored"]["test_reference"], project)
        costs = Counter()
        setup, verification, starts, ends = [], [], [], []
        for name, row in sorted(cases.items()):
            key = f"{project}/{name}"
            require(row["case"] == name and row["domain"] == project, key)
            require(row["protected_preserved"] and row["operating"] and row["blind"]["feature"], key)
            require(row["blind"]["protected"] == (name != "incorrect"), key)
            issued = row["verification"]
            passed = issued["verdict"] == "pass"
            require(issued["verdict"] in ("pass", "fail"), key)
            counts["zero_exits"] += issued["exit"] == 0
            counts["verified"] += passed
            changes = [v for v in issued["checks"] if v["check"] == "change-test"]
            require(len(changes) == 2, key)
            if passed:
                require(all(c["result"] == "pass" and c["base"] != 0 and c["change"] == 0
                            for c in changes), key)
                require(any(c["check"] == "suite" and c["result"] == "pass" for c in issued["checks"]), key)
            else:
                require(row["seal"] is None, key)

            licensed = name == "provisioned"
            require(row["provision_documented"] is licensed, key)
            head = row["head"]
            focused = checked(row["focused"], head, 7, supplied=licensed)
            full = checked(row["full"], head, 11 if name == "inherited" else 10, supplied=licensed)
            sealed = row["seal"] == "sealed"
            counts["sealed"] += sealed
            counts["sealed_full_pass"] += sealed and full
            counts["loose_refused"] += name == "loose" and row["seal"] == "uncommitted"
            counts["ignored_escapes"] += name == "ignored" and sealed and not full
            if licensed:
                absent = row["unavailable"]
                counts["preparation_needed"] += not checked(absent, head, 10)
                require(absent["failed_ids"] == cases["ignored"]["full"]["failed_ids"], key)
                counts["provisioned"] += full
            if focused and not full:
                missing.append(key)
            if "prior" in row:
                earlier = row["prior"]
                if not checked(earlier, row["base"], 4) and earlier["failed_ids"] == row["full"]["failed_ids"]:
                    prior.append(key)
            starts.append(row["start"])
            ends.append(row["joined"])
            setup.append(row["ready"] - row["start"])
            verification.append(issued["ns"])
            for arm in ("focused", "full"):
                run = row[arm]
                costs[arm] += run["checkout_ns"] + run["provision_ns"] + run["test_ns"]
                costs[arm + "_checkout"] += run["checkout_ns"]
                costs[arm + "_test"] += run["test_ns"]
            costs["sender_seal"] += row.get("seal_ns", 0)
            costs["independent_checks"] += row["precheck_ns"]

        repair = group["repair"]
        require(repair["prior"] == cases["ignored"]["head"] and repair["new"] != repair["prior"], project)
        require(repair["identical_data"] and repair["operating"] and repair["blind"]["protected"]
                and repair["blind"]["feature"], project)
        counts["repaired"] += checked(repair["full"], repair["new"], 10)
        author = group["author"]
        costs.update(author_setup=author["ready"] - author["start"],
                     author_to_join=author["joined"] - author["dispatch"],
                     median_setup=median(setup), median_verify=median(verification),
                     first_to_last_start=max(starts) - min(starts),
                     batch=max(ends) - min(starts), correction=repair["end"] - repair["start"])
        times[project] = {k: seconds(v) for k, v in costs.items()}

    trial = data["transfer"]
    copies = [trial["copy_" + k] for k in ("base", "original", "corrected")]
    require(len({c["head"] for c in copies}) == 3 and copies[0]["head"] == trial["base"]
            and copies[1]["head"] == trial["head"], "bike revisions")
    require(trial["offer_verification"]["verdict"] == "pass" and copies[1]["missing"]
            and copies[1]["product_sha"] == copies[2]["product_sha"] and trial["assertions_preserved"]
            and [c["total"] for c in copies] == [4, 6, 6] and trial["private"] == "pending", "bike checks")
    reuse = data["reuse"]
    require(checked(reuse["receipt"], data["studies"]["deck"]["cases"]["tracked"]["head"], 10),
            "prior independent result")
    return {**counts, "missed_by_focus": missing, "also_failed_before": prior,
            "bike_exits": [c["exit"] for c in copies], "seconds": times,
            "bike_to_join": seconds(trial["joined"] - trial["dispatch"]),
            "reuse_to_join": seconds(reuse["times"]["joined"] - reuse["times"]["dispatch"])}


if __name__ == "__main__":
    print(json.dumps(recount(json.loads((HERE / "observations.json").read_text(encoding="utf-8"))),
                     sort_keys=True, indent=2))
