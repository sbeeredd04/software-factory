"""First contact with a repository must not run its checks or change its state."""
import json

from conftest import git
from dynrepos import PYTHON_PYTEST, commit, make_repo
from test_sstack_startup import launch


PRIVATE = "private-readiness-canary"


def snapshot(root):
    return {path.relative_to(root): (path.stat().st_mtime_ns, path.read_bytes() if path.is_file() else None)
            for path in root.rglob("*")}


def inspect(root):
    before = snapshot(root)
    result = launch(root, "readiness", CLAUDE_PROJECT_DIR="", GIT_CEILING_DIRECTORIES=str(root.parent))
    assert result.returncode == 0 and not result.stderr, result.stdout
    assert snapshot(root) == before
    assert PRIVATE.encode() not in result.stdout
    report = json.loads(result.stdout)
    assert report["schema"] == 1
    return report


def test_repository_boundaries_do_not_initialize_anything(tmp_path, project):
    outside = tmp_path / "empty folder"
    outside.mkdir()
    assert inspect(outside)["repository"] == "outside"
    git(outside, "init", "-q")
    assert inspect(outside)["repository"] == "unborn"
    report = inspect(project)
    assert report["repository"] == "committed" and report["installation"]["installed"] is False
    assert any("setup" in step for step in report["recommendations"])
    assert not (project / ".factory").exists()


def test_healthy_portable_project_still_needs_principles_and_proof(cli, tmp_path):
    root = make_repo(tmp_path / "guided", {**PYTHON_PYTEST, "AGENTS.md": PRIVATE, "docs/PRINCIPLES.md": PRIVATE,
                                         "docs/ARCHITECTURE.md": PRIVATE, "FEATURES.md": PRIVATE})
    assert cli(root, "setup", "--portable", "--commit")[0] == 0
    report = inspect(root)
    assert report["unreadable"] == []
    assert report["installation"]["healthy"] and report["installation"]["profile"] == "portable"
    assert report["project"]["guides"] == ["AGENTS.md"]
    assert report["project"]["principle_sources"] == ["docs/PRINCIPLES.md"]
    assert report["project"]["architecture"] == ["docs/ARCHITECTURE.md"]
    assert report["project"]["feature_sources"] == ["FEATURES.md"]
    assert report["principles"]["registered"] == 0
    assert any("guidance" in step for step in report["recommendations"])
    assert report["verification"]["recipe"] == "missing" and report["project"]["check_candidates"] > 0
    assert report["features"]["mapped"] == 0
    assert all(report["harness"][k] == "unverified" for k in ("hooks", "permissions", "reviewer"))


def test_counts_keep_private_checks_and_decisions_out_of_the_report(cli, project):
    def write(*args):
        code, response, _ = cli(project, *args)
        assert code == 0, response

    write("setup", "--portable", "--commit")
    command = "touch " + PRIVATE
    write("config", "set-checks", "--test", command, "--lint", command)
    write("intent", "append", "--type", "principle", "--text", PRIVATE + " principle")
    write("intent", "append", "--type", "decision", "--text", PRIVATE + " decision")
    write("intent", "append", "--type", "decision", "--pending", "--text", PRIVATE + " proposal")
    write("feature", "add", "send", "--title", "Send", "--file", "send.py", "--writes", "orders", "--test", command)
    write("feature", "add", "read", "--title", "Read", "--file", "read.py", "--reads", "orders", "--test", command)
    write("feature", "link", "send", "read", "--data", "orders", "--test", command)
    report = inspect(project)
    assert report["verification"] == {"tests": 1, "lint": 1, "recipe": "missing", "stale": False}
    assert report["memory"] == {"active": 2, "decisions": 1, "lessons": 0, "pending": 1}
    assert report["principles"]["registered"] == report["principles"]["advisory"] == 1
    assert report["principles"]["enforced"] == 0
    graph = report["features"]
    assert graph["mapped"] == 2 and graph["declared_link_checks"] == 1 and graph["invalid_link_checks"] == 0
    assert graph["behavior"] == "unverified" and graph["reads_without_writer"] == 0
    write("feature", "update", "send", "--writes", "other")
    changed = inspect(project)["features"]
    assert changed["invalid_link_checks"] == 1 and changed["reads_without_writer"] == 1
    assert not (project / PRIVATE).exists()


def test_readiness_does_not_reprove_a_stale_recipe(cli, tmp_path):
    root = make_repo(tmp_path / "stale", PYTHON_PYTEST)
    assert cli(root, "config", "set-checks", "--test", "python3 -m pytest -q")[0] == 0
    assert cli(root, "profile", "prove")[0] == 0
    before = inspect(root)
    assert before["verification"]["recipe"] == "proven" and not before["verification"]["stale"]
    with (root / "pyproject.toml").open("a") as config:
        config.write("# changed\n")
    commit(root)
    after = inspect(root)
    assert after["verification"]["recipe"] == "proven" and after["verification"]["stale"]
    assert any("diagnose" in step for step in after["recommendations"] if step not in before["recommendations"])


def test_unknown_recipe_is_isolated_and_never_echoed(project, cli):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    folder = project / ".factory/profile"
    folder.mkdir(exist_ok=True)
    (folder / "recipe.toml").write_text(f'status = "{PRIVATE}"\n')
    report = inspect(project)
    assert report["unreadable"] == ["verification"] and report["verification"] == {"status": "unknown"}
    assert report["installation"]["healthy"] and report["features"]["mapped"] == 0


def test_readiness_uses_the_current_checkout_and_leaves_a_previous_project_alone(project, tmp_path, cli):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    new = make_repo(tmp_path / "elsewhere", {"sub/f.py": PRIVATE})
    before = snapshot(tmp_path)
    result = launch(new / "sub", "readiness", CLAUDE_PROJECT_DIR=str(project))
    assert result.returncode == 0, result.stdout
    report = json.loads(result.stdout)
    assert report["scope"] == ".." and report["repository"] == "committed"
    assert not report["installation"]["installed"]
    assert report["project"]["languages"] == ["python"]
    assert snapshot(tmp_path) == before


def test_corrupt_map_does_not_hide_other_evidence(project, cli):
    assert cli(project, "setup", "--portable", "--commit")[0] == 0
    (project / ".factory/features.json").write_text(PRIVATE)
    report = inspect(project)
    assert report["features"] == {"status": "unknown"} and report["unreadable"] == ["features"]
    assert report["installation"]["healthy"] and report["verification"]["recipe"] == "missing"


def test_link_gaps_distinguish_no_edges_from_missing_and_stale_checks(project, cli):
    def change(*args):
        code, report, _ = cli(project, "feature", *args)
        assert code == 0, report

    def counts(total, unassigned, declared=0, invalid=0):
        report = inspect(project)
        graph = report["features"]
        assert (graph["declared_links"], graph["unassigned_links"]) == (total, unassigned)
        assert (graph["declared_link_checks"], graph["invalid_link_checks"]) == (declared, invalid)
        assert graph["behavior"] == "unverified"
        assert any("feature gaps" in step for step in report["recommendations"]) == bool(unassigned or invalid)

    command = "touch " + PRIVATE
    change("add", "send", "--title", "Send", "--writes", "orders/item", "--test", command)
    counts(0, 0)
    change("add", "read", "--title", "Read", "--reads", "orders/*", "--reads", "orders/item", "--test", command)
    counts(1, 1)
    change("link", "send", "read", "--data", "orders/item", "--test", command)
    counts(1, 0, declared=1)
    change("add", "retry", "--title", "Retry", "--writes", "orders/item", "--test", command)
    counts(2, 1, declared=1)
    change("update", "read", "--test", "touch replaced")
    counts(2, 2, declared=1, invalid=1)
