import argparse
import json
from pathlib import Path

import displays


def main():
    commands = {"stops": displays.stops, "count": displays.count, "labels": displays.labels}
    parser = argparse.ArgumentParser(description="Prepare a museum tour from a collection file.")
    parser.add_argument("command", choices=commands)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()
    works = json.loads(args.file.read_text(encoding="utf-8"))
    for line in commands[args.command](works):
        print(line)


if __name__ == "__main__":
    main()
