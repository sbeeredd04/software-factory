"""Read CSV on stdin and print a GitHub Markdown table on stdout."""
from __future__ import annotations

import argparse
import csv
import sys

ALIGNS = ("left", "center", "right")


def is_number(text: str) -> bool:
    try:
        float(text)
    except ValueError:
        return False
    return True


def escape(cell: str) -> str:
    return cell.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ").replace("\r", "")


def column_aligns(body: list[list[str]], width: int, forced: str | None) -> list[str]:
    if forced:
        return [forced] * width
    aligns = []
    for col in range(width):
        values = [row[col].strip() for row in body if row[col].strip()]
        aligns.append("right" if values and all(is_number(v) for v in values) else "left")
    return aligns


def separator(align: str, width: int) -> str:
    if align == "center":
        return ":" + "-" * (width - 2) + ":"
    if align == "right":
        return "-" * (width - 1) + ":"
    return "-" * width


def pad(cell: str, align: str, width: int) -> str:
    if align == "right":
        return cell.rjust(width)
    if align == "center":
        return cell.center(width)
    return cell.ljust(width)


def render(rows: list[list[str]], forced: str | None = None) -> list[str]:
    ncols = max(len(row) for row in rows)
    grid = [[escape(c) for c in row] + [""] * (ncols - len(row)) for row in rows]
    header, body = grid[0], grid[1:]
    aligns = column_aligns(body, ncols, forced)
    widths = [max(3, *(len(row[c]) for row in grid)) for c in range(ncols)]

    def line(cells: list[str]) -> str:
        return "| " + " | ".join(cells) + " |"

    out = [line([pad(c, "left", w) for c, w in zip(header, widths)]),
           line([separator(a, w) for a, w in zip(aligns, widths)])]
    out += [line([pad(c, a, w) for c, a, w in zip(row, aligns, widths)]) for row in body]
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mdtable", description=__doc__)
    parser.add_argument("--align", choices=ALIGNS)
    args = parser.parse_args(argv)
    try:
        rows = [row for row in csv.reader(sys.stdin) if row]
    except csv.Error as exc:
        print(f"mdtable: invalid CSV: {exc}", file=sys.stderr)
        return 1
    if not rows:
        print("mdtable: no input", file=sys.stderr)
        return 1
    print("\n".join(render(rows, args.align)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
