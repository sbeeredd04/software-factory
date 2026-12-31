"""Check the recorded Turnstile outcomes, then replay the product examples."""

import csv
import subprocess
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APPS = ("box", "roll")
VERSIONS = ("original", "revised")
CASES = ("ordinary", "lost", "durable", "report", "external")


def main():
    remaining = set(product(APPS, VERSIONS, CASES))
    passes = dict.fromkeys(VERSIONS, 0)
    duplicates = dict.fromkeys(VERSIONS, 0)
    accepted = retried = 0
    with (ROOT / "records.csv").open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["app"], row["version"], row["case"]
            _, version, case = key
            assert key in remaining, key
            remaining.remove(key)
            original = version == "original"
            duplicate = original and case == "durable"
            delayed = case in ("lost", "external") or duplicate
            missed = original and delayed
            price, pack = row["price_merge"], row["pack_merge"]
            assert price and pack and price != pack, key
            assert int(row["signal"]) == (-9 if case in ("lost", "durable", "report") else 0), key
            assert row["proof_base"] == price, key
            assert row["last_receipt"] == (pack if delayed else price), key
            assert int(row["receipts"]) == 1 + duplicate, key
            assert row["restored_tip"] == row["retried_tip"] == pack, key
            assert int(row["accepted"]) == int(row["retry_accepted"]) == 90, key
            assert row["price_check"] == ("skipped" if missed else "fail"), key
            assert row["pack_check"] == "skipped", key
            assert row["verdict"] == ("pass" if missed else "fail"), key
            passes[version] += row["verdict"] == "pass"
            duplicates[version] += int(row["receipts"]) - 1
            accepted += int(row["accepted"])
            retried += int(row["retry_accepted"])
    assert not remaining, remaining
    assert passes == {"original": 6, "revised": 0}
    assert duplicates == {"original": 2, "revised": 0}
    assert accepted == retried == 1800
    for version in VERSIONS:
        print(f"{version}  false passes {passes[version]}/10  duplicate receipts {duplicates[version]}")
    print(f"20 recorded trials  product checks {accepted}/1800  retry {retried}/1800", flush=True)
    subprocess.run([sys.executable, "-IB", ROOT / "products.py"], check=True)


if __name__ == "__main__":
    main()
