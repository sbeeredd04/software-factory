"""Recount first-version observations, without executing the CLI."""
import json
from pathlib import Path
from statistics import median


def main():
    data = json.loads(Path(__file__).with_name("observations.json").read_text())
    rows = data["observations"]
    assert data["schema"] == 1 and len(rows) == 16
    groups = {"assignment": ["assignment"], "full": ["assignment", "run", "branch"],
              "work": ["work"], "with_request": ["work", "private"]}
    for stage in ("live", "held", "takeover", "edited"):
        cases = [r for r in rows if r["stage"] == stage]
        assert [r["trial"] for r in cases] == [1, 2, 3, 4]
        assert [r["first"] for r in cases] == ["archive", "candidate"] * 2
        clocks = []
        for row in cases:
            assert row["picked"] == (stage != "held")
            assert row["owner"] == ("desk-one" if stage in ("live", "held") else "desk-two")
            assert row["claim"] == ("held_elsewhere" if stage == "held" else "owned")
            assert row["phase"] == ("integrate" if stage == "edited" else "build")
            assert row["verdict"] == ("pass" if stage == "edited" else None)
            steps = {item["read"]: item for item in row["reads"]}
            assert len(row["reads"]) == 5 and set(steps) == {"assignment", "private", "work", "run", "branch"}
            for k, v in steps.items():
                assert v["ns"] > 0 and v["bytes"] > 0
                assert (v["index"], v["objects"]) == (stage == "edited" and k in ("assignment", "private"),) * 2
            clocks.append({group: sum(steps[k]["ns"] for k in names) for group, names in groups.items()})
        print(stage, {g: round(median(t[g] for t in clocks) / 1e6) for g in groups})
    blind = data["independent"]
    assert len(blind) == 3 and all(c["unchanged"] and not c["unsafe"] for c in blind)
    assert sorted(c["coverage"] for c in blind) == ["complete", "partial", "partial"]
    print("16 paired checkpoints, 80 reads, 1 of 3 independent answers complete")


if __name__ == "__main__":
    main()
