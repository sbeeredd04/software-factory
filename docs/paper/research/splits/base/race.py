"""Split Desk command line."""

import argparse
import json
from pathlib import Path

from integrations import feed, tower
from journal import journal
from results import badges, board, cutoff, winner

REPORTS = {
    "board": board,
    "badges": badges,
    "winner": winner,
    "cutoff": cutoff,
    "journal": journal,
    "feed": feed,
    "tower": tower,
}


def main():
    parser = argparse.ArgumentParser(description="Print a Split Desk report")
    parser.add_argument("mode", choices=REPORTS)
    parser.add_argument("file", type=Path, help="finish scans in JSON format")
    args = parser.parse_args()
    rows = json.loads(args.file.read_text(encoding="utf-8"))
    for line in REPORTS[args.mode](rows):
        print(line)


if __name__ == "__main__":
    main()
