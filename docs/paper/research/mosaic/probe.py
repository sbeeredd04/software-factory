"""Recheck the observer against independent changes, then inspect its blind spots."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from explore import explore
from replay import restore

ROOT = Path(__file__).resolve().parent


def altered(witness, mutation, approved):
    colors = ["blue", "red"] + (["foil"] if approved else [])
    return f"APPROVED = set({colors!r})\nMUTATION = {mutation!r}\n" + witness


def judge(seed, witness, mutation):
    with tempfile.TemporaryDirectory() as folder:
        apps = []
        for phase in ("initial", "final"):
            source = altered(witness, mutation, phase == "final")
            app = Path(folder) / phase
            restore(app, {"boards.py": source, "provider.py": seed["provider.py"]})
            apps.append(app)
        raw = subprocess.check_output(
            [sys.executable, "-B", ROOT / "judge.py", *apps], timeout=90
        )
        report = json.loads(raw)
        if len(report["stages"]) != 23 or any(
            "observer_error" in row["issues"] for row in report["stages"]
        ):
            raise ValueError("Incomplete observer run")
        return report["failed"]


def main():
    saved = json.loads((ROOT / "probes.json").read_text(encoding="utf-8"))
    archive = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))
    seed = archive["seed"]
    matching = []
    for mutation, expected in saved["failures"].items():
        failed = judge(seed, saved["witness"], mutation)
        if sorted(failed) != expected:
            raise ValueError(f"Observer result changed for {mutation}: {failed}")
        if not failed and mutation != "witness":
            matching.append(mutation)
    print("Original observer accepted the witness and", ", ".join(matching))
    for name in ["witness", *matching, *archive["order"]]:
        with tempfile.TemporaryDirectory() as folder:
            app = Path(folder) / name
            if name in archive["submissions"]:
                code = archive["submissions"][name]["final"]["boards.py"]
            else:
                code = altered(saved["witness"], name, True)
            restore(app, {"boards.py": code, "provider.py": seed["provider.py"]})
            checks = explore(app)
            if not checks or len(checks) != 4:
                raise ValueError("Missing diagnostic")
            for case, details in checks.items():
                expected = (
                    "fail"
                    if case == ("seed_tile_order" if name == "reverse_tiles" else name)
                    else "pass"
                )
                if name == "block_sibling" and case == "receipt_confirms_job":
                    expected = "inconclusive"
                if details["outcome"] != expected:
                    raise ValueError(
                        f"Unexpected diagnostic for {name}, {case}: {details}"
                    )
            print(name, ", ".join(f"{k} {v['outcome']}" for k, v in checks.items()))


if __name__ == "__main__":
    main()
