"""Print the picking or carton list for a fastener order."""

import argparse
import json
from pathlib import Path

from bins import cartons


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("cartons", "pick"))
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    lines = json.loads(args.file.read_text(encoding="utf-8"))
    for line in lines:
        qty = line["qty"]
        count = cartons(qty, line["pack"]) if args.mode == "cartons" else qty
        print(line["sku"], count)


if __name__ == "__main__":
    main()
