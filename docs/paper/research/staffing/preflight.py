"""Offline probe of ticket readiness and feature conflicts. Pass the repository root."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def check(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def snapshot(cli, waiting):
    table = cli("feature", "show")["features"]
    plan = cli("feature", "parallel")
    linked = {key: table[key]["ticket"] for key in plan["pending"]}
    picks = {key: cli("next", "--ticket", tid, "--session", "owner")["ticket"]
             for key, tid in linked.items()}
    eligible = {key for key, tid in linked.items() if picks[key] == tid}
    late = [key for key in plan["group"] if key in eligible]
    # Preserve all exclusions against ongoing work. Apply the same ID order
    # to the remaining candidates, using the CLI's full conflict list.
    conflicts = {frozenset((pair["a"], pair["b"])) for pair in plan["conflicts"]}
    early = []
    for key in plan["free"]:
        if key in eligible and all(frozenset((key, other)) not in conflicts for other in early):
            early.append(key)
    check(picks == {"A": "P" if waiting else "A", "B": "B", "C": "C", "D": "D"}, picks)
    check(plan["busy"] == ["busy"] and plan["free"] == ["A", "B", "C"], plan)
    check(plan["group"] == ["A", "C"] and not plan["unmapped"], plan)
    check(late == (["C"] if waiting else ["A", "C"]), late)
    check(early == (["B", "C"] if waiting else ["A", "C"]), early)
    return {"next_by_feature": picks, "feature_group": plan["group"], "filter_after": late,
            "filter_before": early, "busy": plan["busy"], "conflicts": plan["conflicts"]}


def probe(repo, project):
    binary = repo / "plugins/factory/bin/factory"
    env = dict(PATH=os.environ["PATH"], HOME=str(project.parent), GIT_CONFIG_NOSYSTEM="1",
               FACTORY_NOW="2026-01-01T00:00:00Z", PYTHONDONTWRITEBYTECODE="1")

    def run(*args):
        result = subprocess.run(args, cwd=project, env=env, capture_output=True, text=True,
                                stdin=subprocess.DEVNULL, timeout=60)
        check(result.returncode == 0, (result.stdout, result.stderr))
        return result.stdout

    def cli(*args):
        return json.loads(run(sys.executable, "-B", str(binary), "--project", str(project), *args))

    def commit(message):
        run("git", "add", "-A")
        run("git", "commit", "-qm", message)

    project.mkdir()
    run("git", "init", "-q", "-b", "main")
    run("git", "config", "user.name", "Fixture")
    run("git", "config", "user.email", "fixture@example.invalid")
    (project / "value.txt").write_text("old\n")
    queue = project / "backlog"
    queue.mkdir()
    files = {"A": "shared.py", "B": "shared.py", "C": "solo.py", "D": "occupied.py"}
    for key, path in files.items():
        edge = "after: [P]\n" if key == "A" else ""
        (queue / f"{key}.md").write_text(
            f"---\ntitle: Add report {key}\nstatus: open\n{edge}---\nAdd report {key} in {path}.\n")
    commit("chore: prepare local backlog")
    cli("setup", "--portable")
    cli("queue", "sync")
    check(cli("ticket", "show", "A")["after"] == ["P"], "missing dependency")
    for key, path in files.items():
        cli("feature", "add", key, "--title", key, "--ticket", key, "--file", path)
    cli("feature", "add", "busy", "--title", "Occupied", "--status", "in_progress",
        "--file", "occupied.py")
    commit("chore: map features")
    session = ("--session", "owner")
    cli("begin", "P", *session, "--lane", "fast", "--ask", "Fix value.txt to contain new.")
    before = snapshot(cli, True)
    (project / "value.txt").write_text("new\n")
    (project / "test_value.py").write_text(
        "import unittest\nfrom pathlib import Path\n\nclass Value(unittest.TestCase):\n"
        "    def test_value(self):\n        self.assertEqual(Path('value.txt').read_text().strip(), 'new')\n")
    commit("fix: correct the report value")
    verdict = cli("verify", "P", *session, "--timeout", "30")
    check(verdict["verdict"] == "pass", verdict)
    seal = cli("seal", "P", *session)
    check(seal["phase"] == "done" and not seal["remote"] and not seal["pushed"], seal)
    return {"schema": 1, "before": before, "after": snapshot(cli, False),
            "prerequisite": {"ticket": "P", "verify": verdict["verdict"], "phase": seal["phase"],
                             "integrated": seal["integrated"]}}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as sandbox:
        report = probe(Path(sys.argv[1]).resolve(), Path(sandbox).resolve() / "project")
    print(json.dumps(report, indent=2, sort_keys=True))
