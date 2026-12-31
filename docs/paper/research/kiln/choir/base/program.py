"""Print the concert program."""

import json
import sys
from pathlib import Path


def main(path: Path) -> None:
    shows = json.loads(path.read_text(encoding="utf-8"))
    for show in shows:
        print(show["show"])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
