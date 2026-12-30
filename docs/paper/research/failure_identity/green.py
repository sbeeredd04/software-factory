"""Post-trial cross checks on two apparent repairs. No verifier intervention."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from revision.fresh import cases


def observe(files, command):
    with tempfile.TemporaryDirectory() as tmp:
        for path, source in files.items():
            target = Path(tmp) / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(source, encoding="utf-8")
        result = subprocess.run([sys.executable, *command.split()[1:]], cwd=tmp, text=True,
                                capture_output=True, timeout=10)
        transcript = result.stderr.strip().splitlines()
        assert re.fullmatch(r"OK( .*)?|FAILED .*", transcript[-1])
        return {"exit": result.returncode, "report": transcript[-1]}


def cross(case):
    before, changes = case["files"], case["change"]
    return {label: observe({**tests, "product.py": product}, case["command"])
            for label, tests, product in (
                ("base", before, before["product.py"]),
                ("change", {**before, **changes}, changes["product.py"]),
                ("old_checks_on_new_code", before, changes["product.py"]),
                ("new_checks_on_old_code", {**before, **changes}, before["product.py"]),
            )}


if __name__ == "__main__":
    selected = {c["id"]: c for c in cases() if c["id"] in ("csv_export", "expiry_window")}
    rows = {key: cross(case) for key, case in selected.items()}
    assert rows["expiry_window"]["new_checks_on_old_code"]["exit"] == 0
    assert rows["expiry_window"]["old_checks_on_new_code"]["exit"] == 1
    assert rows["csv_export"]["old_checks_on_new_code"]["report"] == "OK (skipped=1)"
    print(json.dumps(dict(schema=1, cases=rows), indent=2, sort_keys=True))
