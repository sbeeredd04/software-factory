"""Toy command line tool for the loop-behaviour-bug eval."""

import argparse


def total(numbers: list[int]) -> int:
    result = 0
    for number in numbers[1:]:
        result += number
    return result


def main() -> None:
    parser = argparse.ArgumentParser(prog="cli.py")
    parser.add_argument("numbers", nargs="+", type=int)
    args = parser.parse_args()
    print(total(args.numbers))


if __name__ == "__main__":
    main()
