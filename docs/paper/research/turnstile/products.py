"""Replay product edits and check CLI behavior offline with python3 -IB products.py."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def check_report(folder, report, n, expected):
    result = subprocess.run(
        [sys.executable, "-B", "app.py", report, str(n)],
        cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, timeout=5, check=True,
    )
    want = f"{expected}\n".encode("ascii")
    if result.stdout != want:
        raise ValueError(f"{folder.name} {report} {n} expected {want!r}, got {result.stdout!r}")
    return result.stdout


def replay(product, rate, offset, size, code):
    source = ROOT / "fixture" / product
    with tempfile.TemporaryDirectory(dir=ROOT) as workspace:
        final = Path(workspace) / product
        proof = Path(workspace) / "proof"
        shutil.copytree(source / "base", final, copy_function=shutil.copyfile)
        shutil.copyfile(source / "price/price.py", final / "price.py")
        shutil.copytree(final, proof)
        shutil.copyfile(source / "pack/pack.py", final / "pack.py")
        grade = json.loads(subprocess.check_output(
            [sys.executable, "-IB", ROOT / "blind/check.py", final, product], timeout=120,
        ))
        if grade != {"passed": 90, "mismatches": []}:
            raise ValueError(grade)

        # The probe inherited the new price and the original pack size.
        prices = [check_report(proof, "amount", n, rate * n + offset) for n in range(1, 31)]
        app = proof / "app.py"
        app.write_text(app.read_text().replace(
            '    if report == "amount":',
            f'    if report == "mark":\n        print({code} * count)\n    elif report == "amount":',
        ))
        shutil.copyfile(source / "base/price.py", proof / "price.py")
        wrong = 0
        for n, price in enumerate(prices, 1):
            wrong += check_report(proof, "amount", n, (rate - 1) * n + offset) != price
            check_report(proof, "units", n, (n + size - 1) // size)
            check_report(proof, "code", n, code)
            check_report(proof, "mark", n, code * n)
        if wrong != 30:
            raise ValueError(f"{product} reproduced {wrong}/30 price regressions")
        print(f"{product} final {grade['passed']}/90, probe {wrong}/30 wrong prices, "
              "original units, code and mark each 30/30")


if __name__ == "__main__":
    replay("box", rate=4, offset=0, size=5, code=17)
    replay("roll", rate=3, offset=1, size=4, code=21)
