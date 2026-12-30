"""Prepare one isolated study checkout before the operator starts the clock."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
IGNORE = shutil.ignore_patterns(".git", "__pycache__")


def digest(root):
    rows = {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*")) if path.is_file()
    }
    return hashlib.sha256((json.dumps(rows, indent=2, sort_keys=True) + "\n").encode()).hexdigest()


def executable(source, dest):
    shutil.copyfile(source, dest)
    dest.chmod(0o755)


def prepare(args):
    manifest = json.loads((HERE / "arms.json").read_text())
    arm = manifest["slots"].get(args.arm, args.arm)
    plugins = {"sstack": args.sst_root, "pstack": args.pst_root}
    if arm not in (*plugins, "vanilla", "short"):
        raise SystemExit("Unknown arm")
    phase = 2 if args.previous else 1
    job = args.jobdir.absolute()
    if os.path.lexists(job):
        raise SystemExit("Job directory already exists")
    job.mkdir(mode=0o700)
    repo = job / "repo"
    bin_dir = job / "bin"
    bin_dir.mkdir()
    for name in ("python3", "claude", "codex", "cursor-agent"):
        source = args.python if name == "python3" else args.guards / name
        if not source.is_file() or not os.access(source, os.X_OK):
            raise SystemExit(f"Missing executable for {name}")
        (bin_dir / name).symlink_to(source.absolute())

    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(PATH=str(bin_dir) + os.pathsep + os.environ["PATH"],
               PYTHONDONTWRITEBYTECODE="1", GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_ALLOW_PROTOCOL="file")

    def run(*cmd):
        result = subprocess.run(cmd, cwd=repo, env=env, capture_output=True, text=True)
        if result.returncode:
            raise SystemExit(f"{Path(cmd[0]).name} {cmd[1]} exited {result.returncode}")
        return result.stdout.strip()

    if phase == 1:
        shutil.copytree(HERE / "starter", repo, ignore=IGNORE)
    else:
        repo.mkdir()
    run("git", "init", "-q", "-b", "main")
    for key, value in (("user.name", "bench"), ("user.email", "bench"),
                       ("commit.gpgsign", "false"), ("core.hooksPath", os.devnull)):
        run("git", "config", "--local", key, value)
    if phase == 1:
        run("git", "add", ".")
        run("git", "commit", "-qm", "Initial study project")
    else:
        # A local fetch transfers independent objects and adds no remote or extra branches.
        previous = args.previous.resolve() / "repo"
        if not (previous / ".git").is_dir():
            raise SystemExit("Missing previous checkout")
        run("git", "fetch", "--no-tags", "--no-write-fetch-head", "--no-recurse-submodules",
            str(previous), args.head)
        run("git", "checkout", "-q", "-B", "main", args.head)

    target = job / "workflow"
    if arm in plugins:
        shutil.copytree(plugins[arm], target, ignore=IGNORE)
        if digest(target) != manifest["digests"][arm]:
            raise SystemExit("Workflow digest mismatch")
    elif arm == "short":
        shutil.copyfile(HERE / "short.md", job / "short.md")

    if arm == "sstack":
        cli = target / "bin/sstack"
        if phase == 1:
            run(cli, "setup", "--portable")
            run(cli, "config", "set-checks", "--test", "python3 -B -m unittest")
            run(cli, "setup", "--portable", "--commit")
        else:
            run(cli, "repair")
        health = json.loads(run(cli, "doctor"))
        if not health["healthy"] or health.get("profile") != "portable":
            raise SystemExit("Portable workflow failed health check")
        for name in ("sstack", "factory"):
            executable(HERE / "timer.py", bin_dir / name)

    head = run("git", "rev-parse", "HEAD")
    if phase == 2 and head != args.head.lower():
        raise SystemExit("Previous commit mismatch")
    if run("git", "remote") or run("git", "status", "--porcelain"):
        raise SystemExit("Unexpected remote or dirty checkout")
    executable(HERE / "desk", job / "desk")
    for key in ["release"+str(phase), "update"+str(phase), "policy1"] + (["policy2"] if phase==2 else []):
        shutil.copyfile(HERE / (key+".txt"), job / (key+".txt"))
    (job / "phase").write_text(f"{phase}\n")
    print(f"{arm} phase {phase} ready at {head}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("jobdir", type=Path)
    parser.add_argument("arm")
    for arg in ("sst_root", "pst_root", "python", "guards"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--head")
    options = parser.parse_args()
    if (options.previous is None) != (options.head is None):
        parser.error("supply --previous and --head together")
    if options.head is not None and not re.fullmatch(r"[0-9a-fA-F]{40}", options.head):
        parser.error("--head must be a full commit hash")
    try:
        prepare(options)
    except (OSError, shutil.Error, KeyError, ValueError) as exc:
        sys.exit(f"Preparation failed ({type(exc).__name__})")
