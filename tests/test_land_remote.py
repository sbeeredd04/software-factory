"""`factory land ID --remote`: push the lane, open a pull request, merge only on a green factory/verify.

The server-side gate is branch protection on the integration branch that requires the
factory/verify check from the GitHub Actions app. Land never forces a push and never passes
--admin; a merge the server refuses stays refused. gh is a fake on PATH here, so no test talks to
GitHub; the live behaviour is recorded in docs/ARCHITECTURE.md.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from conftest import git
from test_authority import UNATTENDED, grant
from test_land import finish, integration, record, start
from test_unattended_session import AUTOPILOT, guard, mark

FAKE = """#!{python}
import json, os, sys
args = sys.argv[1:]
with open(os.environ["FAKE_GH_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps({{"args": args, "stdin": "" if sys.stdin.isatty() else sys.stdin.read()}}) + "\\n")
script = json.load(open(os.environ["FAKE_GH"], encoding="utf-8"))
key = " ".join(args[:2])
if key == "pr view" and any('"merge"' in line for line in open(os.environ["FAKE_GH_LOG"], encoding="utf-8")):
    key = "pr view merged"
out, code = script.get(key, ["", 0])
if key == "pr list" and "--state" in args and args[args.index("--state") + 1] != "all":
    wanted = args[args.index("--state") + 1].upper()
    out = json.dumps([entry for entry in json.loads(out) if entry.get("state", "OPEN") == wanted])
sys.stdout.write(out)
sys.exit(code)
"""
GREEN = [json.dumps([{"name": "factory/verify", "bucket": "pass"}]), 0]
PENDING = [json.dumps([{"name": "factory/verify", "bucket": "pending"}]), 8]
RED = [json.dumps([{"name": "factory/verify", "bucket": "fail"}, {"name": "factory/verify", "bucket": "pass"}]), 1]
GET_PROTECTION = "api repos/{owner}/{repo}/branches/dev/protection"
UNPROTECTED = ["gh: Branch not protected (HTTP 404)\n", 1]  # REST docs: 404 Resource not found
REFUSED = ["X Pull request #7 is not mergeable: the base branch policy prohibits the merge.\n", 1]


def view(head: str, state: str = "OPEN", reviews: list | None = None, merge_state: str = "BLOCKED") -> dict:
    """What gh pr view --json reports for the pull request."""
    return {"state": state, "headRefOid": head, "mergeStateStatus": merge_state, "latestReviews": reviews or [],
            "reviewDecision": "", "mergeCommit": {"oid": head} if state == "MERGED" else None}


def remote_lane(cli, project: Path, tmp_path: Path, checks: list, merge: list | None = None,
                files: dict | None = None, before_finish=None) -> tuple[Path, dict]:
    """A verified lane, origin a bare repository holding dev, and a fake gh scripted with checks."""
    integration(cli, project)
    bare = tmp_path / "origin.git"
    git(tmp_path, "init", "-q", "--bare", str(bare))
    git(project, "remote", "add", "origin", str(bare))
    git(project, "push", "-q", "origin", "dev")
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    if before_finish:
        before_finish(lane, bare)
    finish(cli, lane, "t1", {"value.txt": "new\n", **(files or {})})
    return lane, fake_gh(tmp_path, git(lane, "rev-parse", "HEAD"), checks, merge)


def fake_gh(tmp_path: Path, head: str, checks: list, merge: list | None = None) -> dict:
    """The environment of a fake gh on PATH, scripted with checks for the pull request of head."""
    script = {"pr list": ["[]", 0], "pr create": ["https://example.invalid/o/r/pull/7\n", 0], "pr checks": checks,
              "pr merge": merge or ["", 0], "pr view": [json.dumps(view(head)), 0],
              "pr view merged": [json.dumps(view(head, state="MERGED")), 0],
              "api graphql": [json.dumps({"data": {"repository": {"pullRequest": {"reviewThreads": {"nodes": []}}}}}), 0]}
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "gh"
    fake.write_text(FAKE.format(python=sys.executable), encoding="utf-8")
    fake.chmod(0o755)
    (tmp_path / "gh.json").write_text(json.dumps(script), encoding="utf-8")
    return {"PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "FAKE_GH": str(tmp_path / "gh.json"),
            "FAKE_GH_LOG": str(tmp_path / "gh.log")}


def calls(tmp_path: Path) -> list[list[str]]:
    log = tmp_path / "gh.log"
    return [json.loads(line)["args"] for line in log.read_text().splitlines()] if log.is_file() else []


def merges(tmp_path: Path) -> list[list[str]]:
    return [args for args in calls(tmp_path) if args[:2] == ["pr", "merge"]]


def remote_land(cli, lane: Path, env: dict, extra: dict | None = None) -> tuple[int, dict]:
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", "--remote", env={**env, **(extra or {})})
    return code, data


def test_a_green_check_merges_the_pull_request_at_the_bound_head_and_the_run_is_done(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    head = git(lane, "rev-parse", "HEAD")
    code, data = remote_land(cli, lane, env)
    assert code == 0 and (data["landed"], data["phase"], data["pr"]) == (True, "done", 7), data
    assert git(tmp_path / "origin.git", "rev-parse", "refs/heads/factory/t1") == head
    create = next(args for args in calls(tmp_path) if args[:2] == ["pr", "create"])
    assert create[create.index("--base") + 1] == "dev" and create[create.index("--head") + 1] == "factory/t1"
    [merge] = merges(tmp_path)
    assert merge[merge.index("--match-head-commit") + 1] == head and "--merge" in merge
    assert "--admin" not in merge and "--auto" not in merge
    landed = [e for e in record(project, "t1")["history"] if e["event"] == "landed"][-1]
    assert landed["detail"]["pr"] == 7, landed


def test_a_pending_check_waits_in_integrate_without_merging(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, PENDING)
    code, data = remote_land(cli, lane, env)
    assert code == 0 and (data["landed"], data["phase"], data["check"]) == (False, "integrate", "pending"), data
    assert merges(tmp_path) == []
    assert "--remote" in data["next_step"]


def test_a_check_that_nothing_reports_is_said_and_not_only_waited_for(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, ["no checks reported on the 'factory/t1' branch", 1])
    code, data = remote_land(cli, lane, env)
    assert (code, data["landed"], data["check"]) == (0, False, "pending"), data
    assert "has no factory/verify check" in data["next_step"] and "has not finished" not in data["next_step"]


def test_a_red_check_sends_the_run_back_to_build_even_beside_a_green_one(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, RED)
    code, data = remote_land(cli, lane, env)
    assert code == 0 and (data["landed"], data["phase"], data["check"]) == (False, "build", "fail"), data
    assert record(project, "t1")["attempts"] == 1
    assert merges(tmp_path) == []


def test_a_merge_the_server_refuses_stays_refused_and_the_run_stays_in_integrate(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN, REFUSED)
    code, data = remote_land(cli, lane, env)
    assert code == 1 and data["error"]["code"] == "merge_blocked", data
    assert "prohibits the merge" in data["error"]["message"]
    assert record(project, "t1")["phase"] == "integrate"
    assert len(merges(tmp_path)) == 1


def test_unattended_without_the_grant_opens_the_pull_request_and_stops_at_merge_ready(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=UNATTENDED)[0] == 0
    code, data = remote_land(cli, lane, env, UNATTENDED)
    assert code == 0 and (data["merge_ready"], data["pr"]) == (True, 7), data
    assert merges(tmp_path) == []
    assert record(project, "t1")["phase"] == "integrate"


def test_unattended_with_the_grant_merges_only_through_the_pull_request(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=UNATTENDED)[0] == 0
    grant(project)
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", env=UNATTENDED)
    assert code == 1 and data["error"]["code"] == "remote_required", data
    code, data = remote_land(cli, lane, env, UNATTENDED)
    assert code == 0 and (data["landed"], data["phase"]) == (True, "done"), data
    assert len(merges(tmp_path)) == 1


def test_unattended_seal_lands_through_the_pull_request(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=UNATTENDED)[0] == 0
    code, data, _ = cli(lane, "seal", "t1", "--session", "t1", env={**env, **UNATTENDED})
    assert code == 0 and (data["land"]["merge_ready"], data["land"]["pr"]) == (True, 7), data


def test_unattended_a_local_merge_does_not_count_as_landed_remotely(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=UNATTENDED)[0] == 0
    git(project, "merge", "-q", "--no-ff", "-m", "local merge", "factory/t1")
    code, data = remote_land(cli, lane, env, UNATTENDED)
    assert code == 0 and (data["landed"], data["merge_ready"]) == (False, True), data


def test_the_lane_is_never_force_pushed(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    git(project, "switch", "-q", "-c", "elsewhere")
    (project / "other.txt").write_text("x\n", encoding="utf-8")
    git(project, "add", "other.txt")
    git(project, "commit", "-q", "-m", "other work")
    git(project, "push", "-q", "origin", "elsewhere:refs/heads/factory/t1")
    git(project, "switch", "-q", "dev")
    code, data = remote_land(cli, lane, env)
    assert code == 1 and data["error"]["code"] == "push_refused", data
    assert merges(tmp_path) == []


def test_a_lane_behind_the_remote_integration_branch_goes_back_to_build_without_an_attempt(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    (project / "moved.txt").write_text("x\n", encoding="utf-8")
    git(project, "add", "moved.txt")
    git(project, "commit", "-q", "-m", "someone else landed")
    git(project, "push", "-q", "origin", "dev")
    code, data = remote_land(cli, lane, env)
    assert code == 0 and (data["landed"], data["phase"], data["check"]) == (False, "build", "behind"), data
    assert record(project, "t1")["attempts"] == 0
    assert "git merge FETCH_HEAD" in data["next_step"] or "git merge origin/dev" in data["next_step"]
    assert merges(tmp_path) == []


def test_unattended_the_guard_denies_gh_merges_and_gate_edits(cli, project):
    integration(cli, project)
    mark(cli, project)
    for command in ("gh pr merge 7 --merge", "gh pr merge 7 --admin --squash",
                    "gh api -X PUT repos/o/r/branches/dev/protection --input p.json",
                    "gh api repos/o/r/statuses/abc -f state=success -f context=factory/verify",
                    "gh api --method DELETE repos/o/r/rulesets/1", "factory remote protect"):
        assert guard(cli, project, command, AUTOPILOT), command
    assert guard(cli, project, "gh pr view 7 --json state", AUTOPILOT) is None
    assert guard(cli, project, "gh api repos/o/r/branches/dev/protection", AUTOPILOT) is None


def test_remote_protect_pins_the_check_to_the_actions_app_and_enforces_admins(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    script = json.loads((tmp_path / "gh.json").read_text())
    script.update({"api -X": ["{}", 0], GET_PROTECTION: UNPROTECTED})
    (tmp_path / "gh.json").write_text(json.dumps(script), encoding="utf-8")
    code, data, _ = cli(project, "remote", "protect", env=env, tty=True)
    assert code == 0 and (data["branch"], data["replaced"]) == ("dev", False), data
    [put] = [line for line in (tmp_path / "gh.log").read_text().splitlines() if '"PUT"' in line]
    body = json.loads(json.loads(put)["stdin"])
    assert body["required_status_checks"] == {"strict": True, "checks": [{"context": "factory/verify", "app_id": 15368}]}
    assert (body["enforce_admins"], body["allow_force_pushes"], body["allow_deletions"]) == (True, False, False)


def test_remote_protect_reports_a_plan_that_refuses_protection(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    script = json.loads((tmp_path / "gh.json").read_text())
    script["api -X"] = ['{"message":"Upgrade to GitHub Pro or make this repository public to enable this feature."}', 1]
    script[GET_PROTECTION] = UNPROTECTED
    (tmp_path / "gh.json").write_text(json.dumps(script), encoding="utf-8")
    code, data, _ = cli(project, "remote", "protect", env=env, tty=True)
    assert code == 1 and data["error"]["code"] == "protection_unavailable", data


def test_remote_protect_reports_a_plan_that_refuses_reading_protection(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    script = json.loads((tmp_path / "gh.json").read_text())
    script.update({"api -X": ["{}", 0], GET_PROTECTION: [
        '{"message":"Upgrade to GitHub Pro or make this repository public to enable this feature."}\ngh: (HTTP 403)\n', 1]})
    (tmp_path / "gh.json").write_text(json.dumps(script), encoding="utf-8")
    code, data, _ = cli(project, "remote", "protect", env=env, tty=True)
    assert code == 1 and data["error"]["code"] == "protection_unavailable", data
    assert '"PUT"' not in (tmp_path / "gh.log").read_text()


def test_remote_protect_does_not_overwrite_existing_protection_without_replace(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    script = json.loads((tmp_path / "gh.json").read_text())
    script.update({"api -X": ["{}", 0], GET_PROTECTION: ['{"required_status_checks": null}', 0]})
    (tmp_path / "gh.json").write_text(json.dumps(script), encoding="utf-8")
    code, data, _ = cli(project, "remote", "protect", env=env, tty=True)
    assert code == 1 and data["error"]["code"] == "protection_exists", data
    assert '"PUT"' not in (tmp_path / "gh.log").read_text()
    code, data, _ = cli(project, "remote", "protect", "--replace", env=env, tty=True)
    assert code == 0 and data["replaced"] is True, data


def test_remote_protect_refuses_when_it_cannot_read_the_protection(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    script = json.loads((tmp_path / "gh.json").read_text())
    script.update({"api -X": ["{}", 0], GET_PROTECTION: ["gh: Bad credentials (HTTP 401)\n", 1]})
    (tmp_path / "gh.json").write_text(json.dumps(script), encoding="utf-8")
    code, data, _ = cli(project, "remote", "protect", env=env, tty=True)
    assert code == 1 and data["error"]["code"] == "gh_failed", data
    assert '"PUT"' not in (tmp_path / "gh.log").read_text()


def test_no_protection_change_from_below_a_claude_process(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    code, data, _ = cli(project, "remote", "protect", env=env, tty="claude")
    assert code == 1 and data["error"]["code"] == "protect_refused", data


def test_no_protection_change_without_a_terminal(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    code, data, _ = cli(project, "remote", "protect", env=env, stdin="")
    assert code == 1 and data["error"]["code"] == "protect_refused", data
    log = tmp_path / "gh.log"
    assert not log.is_file() or '"PUT"' not in log.read_text()


def test_an_unattended_process_cannot_set_protection(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    code, data, _ = cli(project, "remote", "protect", env={**env, **UNATTENDED})
    assert code == 1 and data["error"]["code"] == "protect_refused", data


def test_a_lane_that_adds_a_secret_file_is_never_pushed(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN, files={".env": "TOKEN=not-a-real-token\n"})
    code, data = remote_land(cli, lane, env)
    assert code == 1 and data["error"]["code"] == "secret_in_lane", data
    assert ".env" in data["error"]["message"]
    assert calls(tmp_path) == []
    assert "factory/t1" not in git(tmp_path / "origin.git", "branch", "--list")


def test_a_secret_committed_then_removed_is_still_refused(cli, project, tmp_path):
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    (lane / ".envrc").write_text("export TOKEN=not-a-real-token\n", encoding="utf-8")
    git(lane, "add", ".envrc")
    git(lane, "commit", "-q", "-m", "add envrc")
    git(lane, "rm", "-q", ".envrc")
    git(lane, "commit", "-q", "-m", "drop envrc")
    finish(cli, lane, "t1", {"value.txt": "new\n"})
    code, data, _ = cli(lane, "land", "t1", "--session", "t1", "--remote")
    assert code == 1 and data["error"]["code"] == "secret_in_lane", data
    assert ".envrc" in data["error"]["message"]


def test_a_key_fixture_already_on_the_remote_integration_branch_does_not_block_landing(cli, project, tmp_path):
    def upstream_fixture(lane: Path, bare: Path) -> None:
        other = tmp_path / "other"
        git(tmp_path, "clone", "-q", "-b", "dev", str(bare), str(other))
        (other / "tests").mkdir(exist_ok=True)
        (other / "tests" / "fixture.pem").write_text("not a key\n", encoding="utf-8")
        git(other, "add", "tests/fixture.pem")
        git(other, "-c", "user.name=o", "-c", "user.email=o@example.invalid", "commit", "-q", "-m", "fixture")
        git(other, "push", "-q", "origin", "dev")
        git(lane, "fetch", "-q", "origin", "dev")
        git(lane, "-c", "user.name=o", "-c", "user.email=o@example.invalid", "merge", "-q", "--no-edit", "FETCH_HEAD")

    lane, env = remote_lane(cli, project, tmp_path, GREEN, before_finish=upstream_fixture)
    code, data = remote_land(cli, lane, env)
    assert code == 0 and data["landed"] is True, data


def test_a_secret_under_a_non_ascii_path_is_refused(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN, files={"clé.pem": "not a key\n"})
    code, data = remote_land(cli, lane, env)
    assert code == 1 and data["error"]["code"] == "secret_in_lane" and "clé.pem" in data["error"]["message"], data
    assert calls(tmp_path) == []


def test_a_secret_added_in_a_merge_commit_is_refused(cli, project, tmp_path):
    def evil_merge(lane: Path, bare: Path) -> None:
        git(lane, "switch", "-q", "-c", "side")
        (lane / "s.txt").write_text("s\n", encoding="utf-8")
        git(lane, "add", "s.txt")
        git(lane, "commit", "-qm", "side")
        git(lane, "switch", "-q", "factory/t1")
        git(lane, "merge", "-q", "--no-ff", "--no-commit", "side")
        (lane / "prod.key").write_text("not a key\n", encoding="utf-8")
        git(lane, "add", "prod.key")
        git(lane, "commit", "-qm", "merge side")

    lane, env = remote_lane(cli, project, tmp_path, GREEN, before_finish=evil_merge)
    code, data = remote_land(cli, lane, env)
    assert code == 1 and data["error"]["code"] == "secret_in_lane" and "prod.key" in data["error"]["message"], data


def test_a_pull_request_merged_at_an_older_head_does_not_land_the_new_head(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    head = git(lane, "rev-parse", "HEAD")
    script = json.loads((tmp_path / "gh.json").read_text())
    script["pr list"] = [json.dumps([{"number": 5, "state": "MERGED", "headRefOid": "1" * 40}]), 0]
    old = view("1" * 40, state="MERGED")
    old["mergeCommit"] = {"oid": "2" * 40}
    script["pr view"] = [json.dumps(old), 0]
    script["pr view merged"] = [json.dumps(old), 0]
    (tmp_path / "gh.json").write_text(json.dumps(script))
    code, data = remote_land(cli, lane, env)
    assert any(args[:2] == ["pr", "create"] for args in calls(tmp_path)), calls(tmp_path)
    [merge] = merges(tmp_path)
    assert merge[merge.index("--match-head-commit") + 1] == head


def test_remote_protect_replace_keeps_the_existing_required_checks(cli, project, tmp_path):
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    existing = {"required_status_checks": {"strict": False, "contexts": ["lint", "build", "factory/verify"],
                                           "checks": [{"context": "lint", "app_id": 15368},
                                                      {"context": "build", "app_id": None},
                                                      {"context": "factory/verify", "app_id": None}]}}
    script = json.loads((tmp_path / "gh.json").read_text())
    script.update({"api -X": ["{}", 0], GET_PROTECTION: [json.dumps(existing), 0]})
    (tmp_path / "gh.json").write_text(json.dumps(script), encoding="utf-8")
    code, data, _ = cli(project, "remote", "protect", "--replace", env=env, tty=True)
    assert code == 0 and data["kept_checks"] == ["lint", "build"], data
    [put] = [line for line in (tmp_path / "gh.log").read_text().splitlines() if '"PUT"' in line]
    assert json.loads(json.loads(put)["stdin"])["required_status_checks"] == {"strict": True, "checks": [
        {"context": "factory/verify", "app_id": 15368}, {"context": "lint", "app_id": 15368},
        {"context": "build"}]}
    body = json.loads(json.loads(put)["stdin"])
    assert all(check.get("app_id") != -1 for check in body["required_status_checks"]["checks"]), body
    assert "app_id" not in body["required_status_checks"]["checks"][2], body  # null on GET: omitted, never -1


def merged_on_the_server(tmp_path: Path, head: str) -> None:
    """Somebody merges pull request 7 at head, and the server deletes its branch, as GitHub does after a merge."""
    script = json.loads((tmp_path / "gh.json").read_text(encoding="utf-8"))
    script["pr list"] = [json.dumps([{"number": 7, "state": "MERGED", "headRefOid": head}]), 0]
    script["pr view"] = [json.dumps(view(head, state="MERGED")), 0]
    (tmp_path / "gh.json").write_text(json.dumps(script), encoding="utf-8")
    git(tmp_path / "origin.git", "update-ref", "-d", "refs/heads/factory/t1")


def waiting_for_its_check(cli, project: Path, tmp_path: Path) -> tuple[Path, dict, str]:
    """A lane whose pull request is open and waits on its check, with the claim released: (lane, gh, the head that passed)."""
    lane, env = remote_lane(cli, project, tmp_path, PENDING)
    assert remote_land(cli, lane, env)[1]["check"] == "pending"
    assert cli(project, "run", "claim", "t1", "--session", "t1")[0] == 0
    return lane, env, git(lane, "rev-parse", "HEAD")


def pushed(tmp_path: Path) -> bool:
    return bool(git(tmp_path / "origin.git", "for-each-ref", "refs/heads/factory/t1"))


@pytest.mark.parametrize("where", ["the lane", "the main checkout", "the branch is gone"])
def test_a_pull_request_merged_at_the_head_that_passed_is_landed_from_anywhere_and_nothing_is_pushed(cli, project, tmp_path, where):
    """land --remote asks the server first: the merge is a fact there, whatever is checked out here, and a branch that the
    server deleted after the merge stays deleted."""
    lane, env, head = waiting_for_its_check(cli, project, tmp_path)
    merged_on_the_server(tmp_path, head)
    if where == "the branch is gone":
        git(project, "worktree", "remove", "--force", str(lane))
        git(project, "branch", "-q", "-D", "factory/t1")
    code, data = remote_land(cli, lane if where == "the lane" else project, env)
    assert (code, data["landed"], data["phase"], data["pr"], data["lane_head"]) == (0, True, "done", 7, head), data
    assert not pushed(tmp_path) and not [args for args in calls(tmp_path)[2:] if args[:2] in (["pr", "create"], ["pr", "merge"])]
    assert record(project, "t1")["phase"] == "done"


def test_a_pull_request_merged_at_another_head_lands_nothing_and_the_refusal_names_the_lane(cli, project, tmp_path):
    """The wrong work to keep out: what was merged is not what passed. From another checkout land says where the run's
    branch is, in the words verify and seal use."""
    lane, env, head = waiting_for_its_check(cli, project, tmp_path)
    merged_on_the_server(tmp_path, "0" * 40)
    code, data = remote_land(cli, project, env)
    assert (code, data["error"]["code"]) == (1, "wrong_branch") and f"cd {lane.resolve()}," in data["error"]["message"], data
    assert record(project, "t1")["phase"] == "integrate" and not pushed(tmp_path)


def test_a_run_that_passed_again_is_not_landed_by_the_merge_of_what_it_was_before(cli, project, tmp_path):
    """The pull request was merged at the first head; the lane went on and passed again, so that merge holds less."""
    lane, env, head = waiting_for_its_check(cli, project, tmp_path)
    (lane / "more.txt").write_text("more\n", encoding="utf-8")
    git(lane, "add", "more.txt")
    git(lane, "commit", "-q", "-m", "feat: more")
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", "--timeout", "30")
    assert (code, data["verdict"]) == (0, "pass"), data
    merged_on_the_server(tmp_path, head)
    code, data = remote_land(cli, lane, env)
    assert (code, data["landed"], data["phase"]) == (0, False, "integrate"), data
    assert git(tmp_path / "origin.git", "rev-parse", "refs/heads/factory/t1") == git(lane, "rev-parse", "HEAD")


def test_seal_binds_the_lane_head_before_the_record_names_it(cli, project, tmp_path):
    """The lane went on after the pass and its pull request was merged at that later commit. seal's report names a commit
    only once the patch there is the one that passed, so this merge lands nothing and the record names no such commit."""
    lane, env = remote_lane(cli, project, tmp_path, GREEN)
    assert cli(lane, "run", "claim", "t1", "--session", "t1", env=UNATTENDED)[0] == 0
    (lane / "more.txt").write_text("nobody verified this\n", encoding="utf-8")
    git(lane, "add", "more.txt")
    git(lane, "commit", "-q", "-m", "feat: more")
    merged_on_the_server(tmp_path, git(lane, "rev-parse", "HEAD"))
    code, data, _ = cli(lane, "seal", "t1", "--session", "t1", env={**env, **UNATTENDED})
    assert (code, data["error"]["code"]) == (1, "patch_changed"), data
    assert "report" not in [entry["event"] for entry in record(project, "t1")["history"]]


def test_a_branch_that_is_gone_is_put_back_on_the_commit_that_passed(cli, project, tmp_path):
    """The refusal names the commit that the record holds, so the step works whatever this checkout has checked out."""
    lane, env, head = waiting_for_its_check(cli, project, tmp_path)
    git(project, "worktree", "remove", "--force", str(lane))
    git(project, "branch", "-q", "-D", "factory/t1")
    git(tmp_path / "origin.git", "update-ref", "-d", "refs/heads/factory/t1")
    git(project, "fetch", "-q", "--prune", "origin")
    code, data = remote_land(cli, project, env)
    assert (code, data["error"]["code"]) == (1, "wrong_branch"), data
    assert f"git switch -c factory/t1 {head[:12]}, then run the command again" in data["error"]["message"]
    git(project, "switch", "-q", "-c", "factory/t1", head[:12])
    assert remote_land(cli, project, env)[1]["check"] == "pending"


def test_verify_names_the_commit_that_passed_when_the_branch_was_put_on_the_shared_one(cli, project, tmp_path):
    """dev holds the work as a squash, and the branch was made again at dev: nothing is left to judge there. The work did
    pass, so the refusal says where and which command ends it from there. What each refusal names leads to the end."""
    lane, env, head = waiting_for_its_check(cli, project, tmp_path)
    git(project, "merge", "-q", "--squash", "factory/t1")
    git(project, "commit", "-q", "-m", "t1 as one")
    (project / "other.txt").write_text("somebody else's work\n", encoding="utf-8")
    git(project, "add", "other.txt")
    git(project, "commit", "-q", "-m", "feat: other")
    git(project, "worktree", "remove", "--force", str(lane))
    git(project, "branch", "-q", "-D", "factory/t1")
    git(project, "switch", "-q", "-c", "factory/t1")
    code, data, _ = cli(project, "verify", "t1", "--session", "t1", "--timeout", "30")
    assert (code, data["error"]["code"]) == (1, "already_merged"), data
    assert f"git switch -C factory/t1 {head[:12]}, then factory land t1 --session t1" in data["error"]["message"]
    git(project, "switch", "-q", "-C", "factory/t1", head[:12])
    code, data, _ = cli(project, "land", "t1", "--session", "t1", env=env)
    assert "git worktree add <path> dev), then land again" in data["error"]["message"], data
    git(project, "worktree", "add", "-q", str(tmp_path / "dev"), "dev")
    code, data, _ = cli(project, "land", "t1", "--session", "t1", env=env)
    assert (code, data["landed"], data["phase"]) == (0, True, "done"), data
