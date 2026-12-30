"""Isolated project setup. Invoke once before dispatch with a fresh parent directory."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent


def prepare(root, slot, policy, kernel, guards):
    start = time.monotonic_ns()
    job = root / slot
    job.mkdir()
    repo, kit, tools = job / "repo", job / "workflow", job / "bin"
    tools.mkdir()
    tools.joinpath("python3").symlink_to(sys.executable)
    for cli in ("claude", "codex", "cursor-agent"):
        (tools/cli).symlink_to(guards/cli)
    shutil.copytree(HERE / "starter", repo, ignore=shutil.ignore_patterns("__pycache__", ".git"))
    shutil.copytree(kernel, kit, ignore=shutil.ignore_patterns("__pycache__", ".git"))
    for file in ["bench", "offer.py", "desk.py", "clock.py"]:
        shutil.copyfile(HERE / file, job / file)
    (job / "bench").chmod(0o755)
    for name in ["factory", "sstack"]:
        (tools / name).symlink_to("../bench")
    flags = json.loads((HERE / "policies.json").read_text())
    text = (HERE / "kickoff.md").read_text().replace("ROOT", str(job)).replace("POLICY", flags[policy])
    (job / "kickoff.md").write_text(text)
    env = {**os.environ, "GIT_CONFIG_GLOBAL":os.devnull, "GIT_CONFIG_NOSYSTEM":"1",
           "PYTHONDONTWRITEBYTECODE":"1","PATH":str(tools)+os.pathsep+os.environ["PATH"]}
    def run(*args):
        return subprocess.check_output(args, cwd=repo, env=env, text=True).strip()
    run("git", "init", "-q", "-b", "main")
    for name, value in (("user.name", "bench"), ("user.email", "bench"), ("commit.gpgsign", "false"),
                        ("core.hooksPath", os.devnull)):
        run("git", "config", name, value)
    run("git", "add", ".")
    run("git", "commit", "-qm", "Initial inventory")
    cli = kit / "bin/factory"
    run(cli, "setup", "--portable")
    run(cli, "config", "set-checks", "--test", "python3 -B -m unittest")
    run(cli, "setup", "--portable", "--commit")
    if run("git", "remote") or run("git", "status", "--porcelain"):
        raise RuntimeError("setup did not leave a clean local checkout")
    before = time.monotonic_ns()
    retro = json.loads(run(cli, "improve", "--brief"))
    assert retro["read_only"] and not retro["runs_examined"]
    return dict(slot=slot, policy=policy, head=run("git","rev-parse","HEAD"),
                tree=run("git","rev-parse","HEAD^{tree}"), setup_ms=round((before-start)/1e6,3),
                improve_ms=round((time.monotonic_ns()-before)/1e6,3))


if __name__ == "__main__":
    root, kernel, guards = (Path(p).resolve() for p in sys.argv[1:])
    slots = json.loads((HERE / "slots.json").read_text())["order"]
    jobs = [prepare(root, row["slot"], row["policy"], kernel, guards) for row in slots]
    assert len({job["tree"] for job in jobs}) == 1
    print(json.dumps(dict(schema=1, jobs=jobs), sort_keys=True, indent=2))
