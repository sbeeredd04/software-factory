"""Compare the saved observations. This uses no agent and runs no project commands."""

import json
from pathlib import Path


def differences(reference, candidate):
    if not reference or reference.keys() != candidate.keys():
        raise ValueError("Compare the same nonempty set of visible examples")
    if any(row["exit"] or not row["stdout"] for row in reference.values()):
        raise ValueError("The historical display must be visible")
    return sorted(case for case in reference if candidate[case] != reference[case])


def main():
    data = json.loads(Path(__file__).with_name("observations.json").read_text(encoding="utf-8"))
    names = set(data["card_checks"])
    cards = data["booklets"]
    failed = {key: set(value["failed"]) for key, value in cards.items()}
    if data["schema"] != 1 or len(names) != 47 or any(f - names for f in failed.values()):
        raise ValueError("Unexpected booklet checks")
    print("Booklet flags passing", {k: len(names - v) for k, v in failed.items()})
    print("Gained", sorted(failed["old"] - failed["changed"]))
    print("Lost", sorted(failed["changed"] - failed["old"]))
    for task, runs in [
        ("Booklets", {k: v["samples"] for k, v in cards.items()}),
        ("Timetables", data["timetables"]),
    ]:
        old = runs["old"]
        for stage in ("changed", "ordinary", "draft"):
            lost = differences(old, runs[stage])
            print(f"{task} {stage}: {len(old) - len(lost)}/{len(old)} displays retained")
            if lost:
                first = lost[0]
                row = runs[stage][first]
                expected = old[first]["stdout"].splitlines()[0]
                actual = row["stdout"].partition("\n")[0]
                print(f"  {first}, exit {row['exit']}, expected {expected!r}, saw {actual!r}")
            if lost != (sorted(old) if stage == "changed" else []):
                raise SystemExit("Display comparison does not match the reported observation")


if __name__ == "__main__":
    main()
