"""Reproduce the original loader failure without invoking the workflow or a worker."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def probe():
    case = json.loads((HERE / "loader_case.json").read_text())
    original, revised = case["recovered"], case["revised"]
    if hashlib.sha256(original.encode()).hexdigest() != case["undo_digest"]:
        raise ValueError("example differs from the undo receipt")
    if original.split("\n", 1)[1] != revised.split("\n", 2)[2]:
        raise ValueError("test body changed")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copyfile(HERE / "repo/folio.py", root / "folio.py")
        def run(path, source):
            dest = root / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(source)
            return subprocess.run([sys.executable, "-B", "-E", "-s", "-m", "unittest", path],
                                  cwd=root, capture_output=True, text=True, timeout=10)
        a = run(".factory/tickets/folio/examples/accept-folio.py", original)
        b = run("test_folio_example.py", revised)
    return dict(schema=1, hidden_exit=a.returncode, placed_exit=b.returncode,
                hidden_import_error="ValueError: Empty module name" in a.stderr,
                placed_ran_four="Ran 4 tests" in b.stderr,
                placed_missing_behaviors=all(name in b.stderr for name in
                                             ("crate_best_load", "slot_merged", "title_keys", "fee_balances")))


if __name__ == "__main__":
    print(json.dumps(probe(), indent=2, sort_keys=True))
