"""Second-release operator. Recreate only the local runtime directories on a clean fetch."""
from pathlib import Path
import json
import subprocess
import sys

import observe

original_restart = observe.restart


def clean_checkout(root, first, plugin):
    repo, chosen = original_restart(root, first, None)
    if plugin is None:
        return repo, chosen

    def run(*args):
        return subprocess.check_output(args, cwd=repo, text=True).strip()

    run("git", "switch", "-q", "main")
    cli = plugin / "bin/sstack"
    setup = json.loads(run(cli, "setup"))
    assert set(setup["created"]) <= {".factory/tickets/", ".factory/runs/", ".factory/cache/"}
    assert not run("git", "status", "--porcelain")
    assert run("git", "rev-parse", "HEAD") == chosen
    assert json.loads(run(cli, "doctor"))["healthy"]
    return repo, chosen


if __name__ == "__main__":
    observe.restart = clean_checkout
    observe.observe(Path(sys.argv[1]).resolve(), "second", sys.argv[2])
