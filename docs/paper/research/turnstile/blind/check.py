"""Usage: python3 -IB check.py PRODUCT_PATH box|roll"""

import argparse
import json
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description="Verify both landed changes via the product CLI.")
    parser.add_argument("product_path")
    parser.add_argument("product", choices=("box", "roll"))
    args = parser.parse_args()
    passed = 0
    mismatches = []
    for n in range(1, 31):
        if args.product == "box":
            expected = (4 * n, (n + 3) // 4, 17)
        else:
            expected = (3 * n + 1, (n + 2) // 3, 21)
        for report, value in zip(("amount", "units", "code"), expected, strict=True):
            want = f"{value}\n".encode("ascii")
            case = {"report": report, "n": n, "expected": repr(want)}
            try:
                result = subprocess.run(
                    [sys.executable, "-B", "app.py", report, str(n)],
                    cwd=args.product_path,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    timeout=5,
                )
            except (OSError, subprocess.TimeoutExpired) as error:
                mismatches.append({**case, "error": str(error)})
                continue
            if result.returncode == 0 and result.stdout == want:
                passed += 1
            else:
                mismatches.append({**case, "actual": repr(result.stdout), "exit": result.returncode})
    print(json.dumps({"passed": passed, "mismatches": mismatches}))
    return 0 if passed == 90 else 1


if __name__ == "__main__":
    sys.exit(main())
