"""Recover historical sstack plugin copies in a new directory. No network or host commands."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from versions import digest

HERE = Path(__file__).resolve().parent
BASE = "3daaa4ca46cb7cf756c86118224fc3fc4512b5a4"


def recover(dest, source):
    dest.mkdir()  # Never patch a working checkout or reuse an existing experiment.
    matched = {}
    with tempfile.TemporaryDirectory() as scratch:
        root = Path(scratch)
        prefix = str(root) + "/"
        subprocess.run(["git", "-C", str(source), "rev-parse", "--verify", BASE + "^{commit}"], check=True,
                       stdout=subprocess.DEVNULL)
        env = {"GIT_INDEX_FILE": str(root / ".index")}
        subprocess.run(["git", "-C", str(source), "read-tree", BASE], check=True, env={**os.environ, **env})
        listing = subprocess.check_output(["git", "-C", str(source), "ls-tree", "-rz", "--name-only", BASE,
                                           "--", "plugins/factory"])
        subprocess.run(["git", "-C", str(source), "checkout-index", "--prefix", prefix, "-z", "--stdin"],
                       check=True, input=listing, env={**os.environ, **env})
        core = root / "plugins/factory"

        def patch(path):
            subprocess.run(["git", "apply", "--whitespace=nowarn", str(HERE / path)], cwd=root, check=True)

        def save(name, expected):
            if digest(core) != expected:
                raise ValueError(f"wrong bytes for {name}")
            shutil.copytree(core, dest / name)
            matched[name] = expected

        pilot = json.loads((HERE / "versions.json").read_text())
        patch("from-base.patch")
        save("original", pilot["original"])
        for name in ("candidate", "modules"):
            patch(name + ".patch")
            save(name, pilot[name])
            shutil.rmtree(core)
            shutil.copytree(dest / "original", core)
        patch("quay/from-pilot.patch")
        save("quay-prior", json.loads((HERE / "quay/versions.json").read_text())["prior"])
    return matched


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--source", type=Path, default=HERE.parents[3])
    args = parser.parse_args()
    print(json.dumps(recover(args.destination, args.source), indent=2, sort_keys=True))
