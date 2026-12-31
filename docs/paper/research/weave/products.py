"""Replay product behavior only. Run with python3 -B products.py."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parent
CASES = ("quote_default", "quote_false", "quote_true", "receipt",
         "label_default", "label_false", "label_true")
# Each row specifies overlays, expected receipt command exit, and passes by case.
VARIANTS = {
    "base": ((), 0, (24, 0, 0, 24, 24, 0, 0)),
    "faulty": (("faulty",), 1, (0, 0, 24, 0, 24, 0, 0)),
    "corrected": (("correct",), 0, (24, 24, 24, 24, 24, 0, 0)),
    "dispatch": (("dispatch",), 0, (24, 0, 0, 24, 24, 24, 24)),
    "combined": (("correct", "dispatch"), 0, (24, 24, 24, 24, 24, 24, 24)),
}


def replay(kind, name, overlays, expected_exit, counts):
    fixture = ROOT / "fixture" / kind
    with tempfile.TemporaryDirectory(dir=ROOT) as work:
        for layer in ("base", *overlays):
            shutil.copytree(fixture / layer, work, dirs_exist_ok=True)
        receipt = subprocess.run([sys.executable, "-B", "receipt_check.py"], cwd=work,
                                 capture_output=True, text=True)
        score = json.loads(subprocess.check_output(
            [sys.executable, "-IB", ROOT / "blind/check.py", work, kind], cwd=work
        ))
        print(json.dumps(dict(product=kind, variant=name, receipt_exit=receipt.returncode, **score)))
        assert receipt.returncode == expected_exit, (kind, name, receipt.stderr)
        assert score["by_case"] == dict(zip(CASES, counts, strict=True)), (kind, name, score)
        assert score["passed"] == sum(score["by_case"].values()), (kind, name, score)
        assert score["total"] == 24 * len(CASES), (kind, name, score)


if __name__ == "__main__":
    for product in ("shop", "desk"):
        for variant, expectations in VARIANTS.items():
            replay(product, variant, *expectations)
