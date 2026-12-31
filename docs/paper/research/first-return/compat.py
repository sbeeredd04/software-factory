"""Extra check suggested at review. This input was outside the planned cases."""
import importlib.util
import json
import sys
import tempfile
from pathlib import Path


def load(folder):
    source = importlib.util.spec_from_file_location('survey', Path(folder) / 'survey.py')
    module = importlib.util.module_from_spec(source)
    source.loader.exec_module(module)
    return module


def run(base, revision, root):
    base.init(root)
    base.site(root, "Z1", "Brook", "restricted")
    base.add(root, "r0", "Z1", "day", "tern", 1)
    first = base.publish(root, "r0", "j0")
    later = revision.publish(root, "r0", "j1")
    digest = json.loads(revision.digest(root, "day", "json"))
    places = first["place"], later["place"], digest[0]["place"]
    print(places)
    if places != ("Brook", "Brook", "Brook"):
        raise SystemExit(1)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        run(load(sys.argv[1]), load(sys.argv[2]), Path(folder))
