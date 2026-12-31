import sys

from label import LABEL
from left import MEMBER
from right import EARLY


def total(seats):
    return seats * max(5, 10 - MEMBER - EARLY)


if __name__ == "__main__":
    report, count = sys.argv[1:]
    values = {"member": MEMBER, "early": EARLY, "label": LABEL}
    print(total(int(count)) if report == "total" else values[report])
