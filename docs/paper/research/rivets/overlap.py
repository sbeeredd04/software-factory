"""Reproduce the same-path staging hazard in disposable Git repositories."""

import os
import subprocess
import tempfile
from pathlib import Path

PRODUCT = Path(__file__).resolve().parent / "product"
PAIR = ("bins.py", "test_app.py")


def git(folder, *args):
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="replay", GIT_AUTHOR_EMAIL="replay",
               GIT_COMMITTER_NAME="replay", GIT_COMMITTER_EMAIL="replay")
    return subprocess.check_output(["git", *args], cwd=folder, env=env, stdin=subprocess.DEVNULL)


def state(desk):
    return (git(desk, "symbolic-ref", "HEAD"), git(desk, "rev-parse", "HEAD"),
            git(desk, "ls-files", "--stage", "-z"),
            {path.name: path.read_bytes() for path in desk.iterdir() if path.is_file()})


def check(root, separate):
    desk = root / "desk"
    desk.mkdir(parents=True)
    git(desk, "init", "-q", "-b", "desk", "--template=")
    approved = {name: (PRODUCT / "release" / name).read_bytes() for name in PAIR}
    for name in PAIR:
        (desk / name).write_bytes((PRODUCT / "starter" / name).read_bytes())
    git(desk, "add", "--", *PAIR)
    git(desk, "commit", "-qm", "initial calculation")
    git(desk, "branch", "release")

    with (desk / "bins.py").open("ab") as draft:
        draft.write(b'\nDESK_REVISION = "pending clerk review"\n')
    git(desk, "add", "--", "bins.py")
    staged = git(desk, "show", ":bins.py")
    for name, data in approved.items():
        (desk / name).write_bytes(data)
    before = state(desk)
    if separate:
        target = root / "release"
        git(desk, "worktree", "add", "-q", str(target), "release")
        for name, data in approved.items():
            (target / name).write_bytes(data)
        git(target, "add", "--", *PAIR)
        git(target, "commit", "-qm", "approved pair")
    else:
        target = desk
        git(target, "commit", "-qm", "approved pair", "--only", "--", *PAIR)

    if any(git(target, "show", "HEAD:" + name) != data for name, data in approved.items()):
        raise SystemExit("Committed bytes differ from the approved pair")
    expected = staged if separate else approved["bins.py"]
    if git(desk, "show", ":bins.py") != expected or (separate and before != state(desk)):
        raise SystemExit("Unexpected state in the original checkout")
    return git(target, "rev-parse", "HEAD^{tree}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder)
        if check(base / "limited", False) != check(base / "linked", True):
            raise SystemExit("Different release trees")
    print("Same committed tree. The path-limited commit replaced the staged draft.")
    print("A separate available branch preserved the desk checkout and staged draft.")
