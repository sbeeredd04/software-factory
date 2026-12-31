"""Offline rehearsal. Never execute command strings read from the project map."""

import os
import shutil
import subprocess
import sys

from conftest import REPO

APP = REPO / "tests/fixtures/app_check"
GUIDE = "docs/verification/print.md"
HELPER = "checks/replay.py"


def test_guide_reaches_the_reader_without_enabling_automatic_execution(cli, tmp_path):
    app = shutil.copytree(APP, tmp_path / "shop")

    def feature(*args):
        code, data, _ = cli(app, "feature", *args)
        assert code == 0, data
        return data

    feature("add", "orders", "--title", "Issue", "--status", "shipped", "--file", "orders.py",
            "--writes", "receipt.events", "--test", "python3 -B messages.py")
    feature("add", "print", "--title", "Print", "--status", "shipped", "--file", "desk.py",
            "--reads", "receipt.events")
    feature("update", "print", "--file", "desk.py", "--file", GUIDE, "--file", HELPER)
    selected = feature("affected", "--file", "orders.py")
    assert selected["reasons"]["print"]["via"] == "orders"
    assert selected["skipped"] == [{"feature": "print", "status": "shipped", "tests": 0}]
    assert selected["tests"] == [{"feature": "orders", "command": "python3 -B messages.py"}]
    entry = feature("show", "print")["feature"]
    assert entry["files"] == ["desk.py", GUIDE, HELPER]
    assert all((app / name).is_file() for name in entry["files"])
    assert feature("affected", "--file", GUIDE)["touched"] == ["print"]


def test_replay_preserves_the_first_slip_and_detects_a_duplicate(tmp_path):
    app = shutil.copytree(APP, tmp_path / "shop")
    work = tmp_path / "fixtures"
    work.mkdir()
    source = app / "orders.py"
    original = source.read_text()
    duplicate = original.replace('"duplicate", False', '"duplicate", True')
    expected = "first pass reply 'issued R7\\n' printer 'R7\\n'\n"
    good = "repeat pass reply 'duplicate R7\\n' printer 'R7\\n'\n"
    bad = "repeat fail reply 'duplicate R7\\n' printer 'R7\\nR7\\n'\n"

    def run(script):
        return subprocess.run([sys.executable, "-B", script], cwd=app, capture_output=True,
                              text=True, env={**os.environ, "TMPDIR": str(work)}, timeout=15)

    for revision, code, verdict, last in (("base", original, 0, good),
                                          ("candidate", duplicate, 1, bad),
                                          ("repair", original, 0, good)):
        source.write_text(code)
        messages = run("messages.py")
        assert messages.returncode == 0 and "Ran 2 tests" in messages.stderr, messages
        observed = run(HELPER)
        print(revision, "suite", messages.returncode, "replay", observed.returncode)
        print(observed.stdout, end="")
        assert (observed.returncode, observed.stdout) == (verdict, expected + last), observed.stderr
        assert not list(work.iterdir())
        assert not list(app.glob("*.txt"))


def test_check_guide_previews_a_project_skill_without_running_or_copying_data(cli, tmp_path):
    app = shutil.copytree(APP, tmp_path / "shop")
    assert cli(app, "feature", "add", "print", "--title", "private title\n!\u0060touch ran\u0060",
               "--file", GUIDE, "--file", "private.py", "--reads", "private.events",
               "--ticket", "private-ticket", "--test", "touch ran")[0] == 0
    assert cli(app, "config", "set-checks", "--test", "touch private-marker", "--lint", "touch lint")[0] == 0

    def files():
        return {path.relative_to(app): path.read_bytes() for path in app.rglob("*") if path.is_file()}

    before = files()
    code, result, raw = cli(app, "feature", "check-guide", "print")
    assert code == 0 and result["draft"] is True and result["name"] == "sstack-check-print"
    assert result == cli(app, "feature", "check-guide", "print")[1]
    assert files() == before
    for text in ("private title", "private.py", "private.events", "private-ticket", "private-marker",
                 "touch", "Issue R7", "allowed-tools", str(app)):
        assert text not in raw
    skill = result["skill_md"]
    assert GUIDE in skill and "feature show print" in skill
    assert "1 configured test" in skill and "1 configured lint" in skill and "1 feature command" in skill
    assert "pending" in skill and "skipped" in skill
    for phrase in ("permission", "known failure", "known success", "cleanup", "unverified", "base", "candidate"):
        assert phrase in skill
    folder = tmp_path / result["name"]
    folder.mkdir()
    (folder / "SKILL.md").write_text(skill)
    lint = subprocess.run([sys.executable, "-B", str(REPO / "scripts/skill_lint.py"), str(folder)],
                          capture_output=True, text=True)
    assert lint.returncode == 0, lint.stdout


def test_check_guide_keeps_missing_proof_explicit_and_refreshes_from_the_map(cli, project):
    feature = "Desk.Print_A"
    assert cli(project, "feature", "add", feature, "--title", "Output", "--status", "shipped")[0] == 0
    code, result, _ = cli(project, "feature", "check-guide", feature)
    assert code == 0 and result["name"].startswith("sstack-check-desk-print-a")
    assert "0 feature commands" in result["skill_md"] and "skipped" in result["skill_md"]
    assert "demonstration" in result["skill_md"] and "feature show Desk.Print_A" in result["skill_md"]
    assert cli(project, "feature", "update", feature, "--test", "false")[0] == 0
    changed = cli(project, "feature", "check-guide", feature)[1]["skill_md"]
    assert "1 feature command" in changed and "eligible" in changed
    assert "false" not in changed and changed != result["skill_md"]


def test_check_guide_needs_a_real_feature_and_valid_config(cli, project):
    for fid, error in (("missing", "not_found"), ("../bad", "invalid_feature")):
        code, result, _ = cli(project, "feature", "check-guide", fid)
        assert code == 1 and result["error"]["code"] == error and "skill_md" not in result
    assert cli(project, "feature", "add", "print", "--title", "Print")[0] == 0
    (project / ".factory/overrides.toml").write_text('[checks]\ntest = [1]\n')
    code, result, _ = cli(project, "feature", "check-guide", "print")
    assert code == 1 and result["error"]["code"] == "corrupt_config" and "skill_md" not in result


def test_guide_names_distinguish_normalized_and_long_feature_ids(cli, project):
    names = set()
    for fid in ("Desk.Print_A", "desk-print-a", "Desk.Print.A", "p" * 64, "p" * 65):
        assert cli(project, "feature", "add", fid, "--title", "Print")[0] == 0
        name = cli(project, "feature", "check-guide", fid)[1]["name"]
        assert len(name) <= 64 and name not in names
        names.add(name)
