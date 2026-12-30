"""One stopwatch per checkout. Launch from the working tree before reading the task."""
import json
import time
from pathlib import Path


def main():
    file = Path(__file__).resolve().with_suffix(".json")
    try:
        with file.open("x") as f:
            start = time.time_ns()
            json.dump({"schema": 1, "start_ns": start}, f)
    except FileExistsError:
        start = json.loads(file.read_text())["start_ns"]
    elapsed = (time.time_ns() - start) / 1e9
    print(f"Elapsed {elapsed:.2f}s. Remaining {240 - elapsed:.2f}s.")


if __name__ == "__main__":
    main()
