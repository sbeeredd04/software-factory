"""Check the saved walkthrough against its Git observations without creating a project."""
import json
from pathlib import Path


def main():
    doc = json.loads(Path(__file__).with_name("observations.json").read_text())
    assert doc["schema"] == 1 and set(doc["runs"]) == {"candidate", "control"}
    checkpoints = {"untracked-files", "tracked-files", "main-files", "lane-files", "clone-files", "new-run-files"}
    for name, run in doc["runs"].items():
        assert len(set(run["setup_commit_files"])) == 4 and run["git_untracked_skills"] == 16
        assert run["original_private_absent_in_clone"] and run["lane_clean"] and run["main_ticket_untracked"]
        assert not run["clone_healthy_before"] and run["clone_owned_phase"] == "build"
        assert set(run["clone_restored"]) == {".factory/tickets/", ".factory/runs/", ".factory/cache/"}
        steps = run["steps"]
        assert set(steps) == checkpoints
        assert all(step["exit"] == (2 if name == "control" else 0) for step in steps.values())
        print(f"{name}: {run['seconds']:.3f} s, six probes, new local run in build")
    candidate = doc["runs"]["candidate"]
    assert candidate["private_marker_absent"]
    steps = candidate["steps"]
    skills = ".agents/skills/sstack*/SKILL.md"
    assert steps["untracked-files"]["counts"][skills] == {"untracked": 16}
    assert steps["tracked-files"]["counts"][skills] == {"indexed": 16}
    assert [step for step in steps if steps[step]["shared"]] == ["lane-files"]
    for step in ("main-files", "lane-files"):
        counts = steps[step]["counts"]
        assert counts[".factory/tickets/"] == {"untracked": 1}
        assert counts[".factory/runs/"] == {"ignored": 4}
        assert counts[".factory/cache/"] == {"ignored": 1}
    clone = steps["clone-files"]["counts"]
    assert clone["sstack-handoffs/"] == {"indexed": 1}
    assert all(path not in clone for path in (".factory/runs/", ".factory/tickets/", ".factory/cache/"))
    assert steps["new-run-files"]["counts"][".factory/tickets/"] == {"untracked": 1}
    print("16 entries, one shared ticket and one reviewed handoff matched")


if __name__ == "__main__":
    main()
