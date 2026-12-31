import argparse
import json
from pathlib import Path

from views import receipt


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("receipt", "tags"))
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    rows = json.loads(args.file.read_text(encoding="utf-8"))
    if args.command == "receipt":
        print(receipt(rows))
    else:
        for row in rows:
            print(row["id"])


if __name__ == "__main__":
    main()
