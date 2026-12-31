"""Compare a product's public fare function with the independent fare schedule."""

import argparse
import json
import sys
from pathlib import Path

ZONES = range(1, 25)


def raised_zones(value):
    if value == "-":
        return set()
    zones = {int(item) for item in value.split(",")}
    if not zones.issubset(ZONES):
        raise argparse.ArgumentTypeError("zones must be in 1..24")
    return zones


def check(fare, service, raised):
    passed = 0
    mismatches = []
    for zone in ZONES:
        if service == "ferry":
            rate = 40 + 3 * zone + (2 if zone in raised else 0)
            fee = 0
        else:
            rate = 25 + 4 * zone + (3 if zone in raised else 0)
            fee = 7
        for riders in range(1, 9):
            expected = rate * riders + fee
            try:
                actual = fare(zone, riders)
            except Exception as error:
                actual = type(error).__name__
            if actual == expected:
                passed += 1
            else:
                mismatches.append({
                    "zone": zone, "riders": riders, "expected": expected, "actual": actual
                })
    return {"passed": passed, "mismatches": mismatches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", type=Path)
    parser.add_argument("service", choices=("ferry", "rail"))
    parser.add_argument("raised", type=raised_zones)
    args = parser.parse_args()
    if not (args.product / "fares.py").is_file():
        parser.error("product must contain fares.py")
    sys.path.insert(0, str(args.product.resolve()))
    from fares import fare

    print(json.dumps(check(fare, args.service, args.raised), default=str))


if __name__ == "__main__":
    main()
