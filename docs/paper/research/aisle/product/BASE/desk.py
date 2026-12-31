"""Print festival box office reports from a screening export."""

import argparse
import json
from pathlib import Path


def paid_total(screening):
    return sum(sale["qty"] for sale in screening["sales"] if sale["kind"] == "paid")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", choices=["sales"])
    parser.add_argument("file", type=Path)
    args = parser.parse_args()

    screenings = json.loads(args.file.read_text(encoding="utf-8"))
    for screening in screenings:
        print(screening["hall"], paid_total(screening), sep="\t")


if __name__ == "__main__":
    main()
