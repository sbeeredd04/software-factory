"""H45c driver: 20 lane scenarios, land's decision recorded to $H45C_OUT (JSON lines)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from conftest import git
from test_land import integration, land, start

OUT = Path(os.environ["H45C_OUT"])
VERIFY = ("--timeout", "60")


def verify(cli, lane: Path) -> None:
    code, data, _ = cli(lane, "verify", "t1", "--session", "t1", *VERIFY)
    assert code == 0 and data["verdict"] == "pass", data


def commit(lane: Path, message: str = "feat: t1", *extra: str) -> None:
    git(lane, "add", "-A")
    git(lane, "commit", "-q", "-m", message, *extra)


def setup_lane(cli, project: Path, text: str = "new\n    keep\nend\n", ignore: bool = False) -> Path:
    integration(cli, project)
    if ignore:
        (project / ".gitignore").write_text((project / ".gitignore").read_text() + "scratch.log\n"
                                            if (project / ".gitignore").exists() else "scratch.log\n")
        git(project, "add", "-A")
        git(project, "commit", "-q", "-m", "chore: ignore scratch.log")
    lane = start(cli, project, "t1", "grep -q new value.txt")
    (lane / "value.txt").write_text(text, encoding="utf-8")
    verify(cli, lane)
    return lane


def move_dev(project: Path, path: str = "other.txt") -> None:
    target = project / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("dev moved\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "chore: dev moves")


def s_R1(cli, p, lane):
    commit(lane, "feat: first words"); git(lane, "commit", "-q", "--amend", "-m", "feat: other words")
def s_R2(cli, p, lane):
    final = (lane / "value.txt").read_text()
    (lane / "value.txt").write_text("new\n"); commit(lane, "feat: part one")
    (lane / "value.txt").write_text(final); commit(lane, "feat: part two")
def s_R3(cli, p, lane):
    commit(lane, "feat: one"); base = git(p, "rev-parse", "dev")
    git(lane, "reset", "-q", "--soft", base); commit(lane, "feat: recommitted")
def s_R4(cli, p, lane):
    commit(lane)
    env = {**os.environ, "GIT_COMMITTER_DATE": "2030-01-01T00:00:00Z"}
    import subprocess
    subprocess.run(["git", "commit", "-q", "--amend", "--no-edit", "--author", "Other <o@example.com>",
                    "--date", "2030-01-01T00:00:00Z"], cwd=lane, env=env, check=True)
def s_W1(cli, p, lane):
    (lane / "value.txt").write_text("new\n  keep\nend\n"); commit(lane)
def s_W2(cli, p, lane):
    (lane / "value.txt").write_text("new   \n    keep\nend\n"); commit(lane)
def s_W3(cli, p, lane):
    (lane / "value.txt").write_text("new\n\n    keep\nend\n"); commit(lane)
def s_W4(cli, p, lane):
    (lane / "value.txt").write_bytes(b"new\r\n    keep\r\nend\r\n"); commit(lane)
def s_U1(cli, p, lane):
    commit(lane); (lane / "extra.txt").write_text("extra\n")
def s_U2(cli, p, lane):
    commit(lane); (lane / "scratch.log").write_text("log\n")
def s_U3(cli, p, lane):
    commit(lane); (lane / "extra.txt").write_text("extra\n"); commit(lane, "feat: extra")
def s_U4(cli, p, lane):
    commit(lane)  # value.txt was untracked at verify
def s_B1(cli, p, lane):
    commit(lane); move_dev(p); git(lane, "rebase", "-q", "dev")
def s_B2(cli, p, lane):
    commit(lane); move_dev(p, "docs/notes.txt"); git(lane, "rebase", "-q", "dev")
def s_B3(cli, p, lane):
    commit(lane); move_dev(p); git(lane, "merge", "-q", "--no-edit", "dev")
def s_B4(cli, p, lane):
    commit(lane); move_dev(p)
def s_E1(cli, p, lane):
    commit(lane); (lane / "value.txt").write_text("new\n    changed\nend\n"); commit(lane, "fix: edit")
def s_E2(cli, p, lane):
    commit(lane); (lane / "a.txt").write_text("1\n2\n"); commit(lane, "fix: edit a")
def s_E3(cli, p, lane):
    commit(lane); (lane / "value.txt").unlink(); commit(lane, "fix: delete")
def s_E4(cli, p, lane):
    (lane / "value.txt").write_text("new\n    other\nend\n"); (lane / "value.txt").write_text("new\n    keep\nend\n"); commit(lane)


IDS = ["R1", "R2", "R3", "R4", "W1", "W2", "W3", "W4", "U1", "U2", "U3", "U4", "B1", "B2", "B3", "B4", "E1", "E2", "E3", "E4"]


@pytest.mark.parametrize("sid", IDS)
def test_scenario(cli, project: Path, sid: str):
    lane = setup_lane(cli, project, ignore=(sid == "U2"))
    globals()[f"s_{sid}"](cli, project, lane)
    code, data = land(cli, lane, "t1")
    decision = "land" if code == 0 and (data or {}).get("landed") else "refuse"
    err = ((data or {}).get("error") or {}).get("code")
    with OUT.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"id": sid, "exit": code, "decision": decision, "code": err,
                             "message": ((data or {}).get("error") or {}).get("message")}) + "\n")
