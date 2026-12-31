"""Run actual tests in a disposable copy: mutate.py PATH KIND -- COMMAND ..."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

CHANGES = {
    "gift5": ("gift", "(jars + 4) // 5"),
    "gift9": ("gift and jars == 9", "2"),
    "standard6": ("not gift", "(jars + 5) // 6"),
}


def add_mutation(folder: Path, kind: str) -> None:
    """Append a public API wrapper only to orders.py in a fresh disposable copy."""
    condition, result = CHANGES[kind]
    source = folder / "orders.py"
    if source.is_symlink() or not source.is_file() or source.stat().st_nlink != 1:
        raise ValueError("expected a private copy of orders.py")
    with source.open("a", encoding="utf-8") as handle:
        handle.write(f"""

_unmutated_cartons = cartons


def cartons(jars, *, gift=False):
    if {condition}:
        return {result}
    return _unmutated_cartons(jars, gift=gift)
""")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("kind", choices=CHANGES)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command
    if command[:1] == ["--"]:
        command = command[1:]
    if not command:
        parser.error("supply a test command relative to the copy")
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / "product"
        shutil.copytree(args.path, copy, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        add_mutation(copy, args.kind)
        env = dict(os.environ, PYTHONPATH=str(copy), PYTHONDONTWRITEBYTECODE="1")
        return subprocess.run(command, cwd=copy, env=env).returncode


if __name__ == "__main__":
    raise SystemExit(main())
