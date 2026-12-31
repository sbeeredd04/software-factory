"""Print festival box office reports from a screening export."""

import argparse
import json
from pathlib import Path


def paid_total(screening):
    return sum(sale["qty"] for sale in screening["sales"] if sale["kind"] == "paid")


def standby_places(screening):
    reserved = sum(
        sale["qty"]
        for sale in screening["sales"]
        if sale["kind"] in {"paid", "pass", "voucher"}
    )
    return screening["capacity"] - reserved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", choices=["sales", "standby"])
    parser.add_argument("file", type=Path)
    args = parser.parse_args()

    screenings = json.loads(args.file.read_text(encoding="utf-8"))
    for screening in screenings:
        if args.report == "standby":
            count = standby_places(screening)
            if count <= 0:
                continue
        else:
            count = paid_total(screening)
        print(screening["hall"], count, sep="\t")


if __name__ == "__main__":
    main()
