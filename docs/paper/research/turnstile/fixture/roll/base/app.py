import sys

from pack import units
from price import amount


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Usage: app.py amount|units|code N")
    report, quantity = sys.argv[1:]
    try:
        count = int(quantity)
    except ValueError:
        raise SystemExit("N must be an integer from 1 through 30") from None
    if not 1 <= count <= 30:
        raise SystemExit("N must be an integer from 1 through 30")

    if report == "amount":
        print(amount(count))
    elif report == "units":
        print(units(count))
    elif report == "code":
        print(21)
    else:
        raise SystemExit("Unknown report")


if __name__ == "__main__":
    main()
