"""Toy command line tool for the loop-behaviour eval."""

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(prog="cli.py")
    parser.add_argument("name", nargs="?", default="world")
    args = parser.parse_args()
    print(f"hello {args.name}")


if __name__ == "__main__":
    main()
