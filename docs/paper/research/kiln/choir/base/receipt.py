"""Print a staff receipt for a concert program."""

import json
import sys
from pathlib import Path


def main(path: Path) -> None:
    shows = json.loads(path.read_text(encoding="utf-8"))
    print(f"shows={len(shows)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
