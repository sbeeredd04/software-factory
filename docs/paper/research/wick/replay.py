"""Replay the saved product checks and compare them with the two CLI records."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from mutate import add_mutation

# Names and locations come from the completed regression runs. Never execute
# a shell command from a fixture header.
ACTIVE = {
    "fir": {"accept-supply.py": "test_supply_receipts"},
    "elm": {"accept-gift.py": "test_reserved_gift", "accept-capacity.py": "test_carton_capacity"},
}
RETIRED = {
    "fir": {"accept-receipts.py": "test_reserved_receipts"},
    "elm": {"accept-standard.py": "test_reserved_standard"},
}
PROBES = ("clean", "gift5", "gift9", "standard6")


def require(value, *detail):
    if not value:
        raise ValueError(detail)


def install(folder, worker, job):
    for group in ("common", job):
        for file in (ROOT / group).glob("*.src"):
            shutil.copyfile(file, folder / file.stem)
    for file in (ROOT / worker).glob("test_*.src"):
        if (file.stem == "test_cartons.py") == (job == "supply"):
            shutil.copyfile(file, folder / file.stem)


def outputs(folder, job, probe):
    raw = subprocess.check_output([sys.executable, "-IB", ROOT / "check.py", folder])
    data = json.loads(raw)
    gift_counts = {"gift5": 10, "gift9": 47}.get(probe, 48)
    standard_counts = 24 if probe == "standard6" or job == "labels" else 96
    want = {
        "gift_counts": (gift_counts, 48),
        "gift_receipts": (10 * gift_counts, 480),
        "new_standard_counts": (standard_counts, 96),
        "new_standard_receipts": (10 * standard_counts, 960),
        "stock_default": (480, 480),
    }
    if job == "labels":
        want.update(old_standard_counts=(96, 96), old_standard_receipts=(960, 960),
                    stock_false=(480, 480), stock_true=(480, 480))
    for key, (hits, total) in want.items():
        require(data[key] == dict(correct=hits, total=total, errors=0), job, probe, key, data[key])


def suite(folder, module="discover"):
    pattern = "test*.py" if module == "discover" else module + ".py"
    result = subprocess.run(
        [sys.executable, "-IB", "-m", "unittest", "discover", "-s", ".", "-p", pattern, "-q"],
        cwd=folder, capture_output=True, text=True, timeout=20,
    )
    lines = result.stderr.splitlines()
    failed = sorted({line.split()[1] for line in lines if line.startswith("FAIL: ")})
    require(any(line.startswith("Ran ") and not line.startswith("Ran 0 ") for line in lines)
            and "ERROR" not in result.stderr and result.returncode == int(bool(failed)),
            module, result.stderr)
    return result.returncode, " ".join(failed) or "-", result.stderr


def examples(folder, worker, files, witness):
    failed = []
    for file, module in files.items():
        src = ROOT / worker / (file + ".src")
        path = folder / (module + ".py")
        require(src.read_text().splitlines()[1] == "# at: " + path.name, file)
        shutil.copyfile(src, path)
        rc, _, stderr = suite(folder, module)
        path.unlink()
        if rc:
            require(witness in stderr, file, stderr)
            failed.append(file)
    return int(bool(failed)), " ".join(failed) or "-"


def replay(worker, probe):
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        install(folder, worker, "supply")
        if probe != "clean":
            add_mutation(folder, probe)
        outputs(folder, "supply", probe)
        rc, tests, stderr = suite(folder)
        gift = probe in ("gift5", "gift9")
        if rc:
            require(("jars=9" if gift else "jars=13") in stderr and
                    ("2 != 3" if gift else "3 != 2") in stderr, worker, probe, stderr)
        witness = "'07a / 2' != '07a / 3'" if gift else "'B02 / 3' != 'B02 / 2'"
        status, failed = examples(folder, worker, ACTIVE[worker], witness)
        require(rc == status == int(probe != "clean"), worker, probe, rc, status)
        return [worker, probe, str(rc), tests, str(status), failed]


def commands():
    with (ROOT / "commands.csv").open() as stream:
        calls = list(csv.DictReader(stream))
    for worker in ACTIVE:
        observed = [(c["job"], c["command"], c["verdict"]) for c in calls
                    if c["worker"] == worker and c["command"] in ("verify", "retire")]
        require(observed == [("labels", "verify", "pass"), ("supply", "verify", "fail"),
                             ("supply", "retire", "-"), ("supply", "verify", "pass")], observed)
    intervals = sorted((int(c["start_ns"]), int(c["end_ns"])) for c in calls)
    last = elapsed = 0
    for start, end in intervals:
        require(0 <= start <= end, start, end)
        elapsed += max(0, end - max(start, last))
        last = max(last, end)
    print(f"{len(calls)} CLI calls occupied {elapsed / 1e9:.3f} seconds after removing overlap.")


def main():
    commands()
    with (ROOT / "rows.csv").open() as stream:
        expected = list(csv.reader(stream))[1:]
    rows = []
    for worker in ACTIVE:
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            install(folder, worker, "labels")
            outputs(folder, "labels", "clean")
            require(suite(folder)[0] == 0, worker, "stock cards")
            # This checkout retains the first release's shipping behavior.
            require(examples(folder, worker, RETIRED[worker], "")[0] == 0, worker, "old standard")
        for probe in PROBES:
            rows.append(replay(worker, probe))
    require(rows == expected, rows, expected)
    print("Both stock card deliveries passed all three formats and retained earlier shipping.")
    for row in rows:
        print(*row)


if __name__ == "__main__":
    main()
