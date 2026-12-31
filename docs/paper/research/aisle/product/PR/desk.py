"""Print festival box office reports from a screening export."""

import argparse
import json
from pathlib import Path


REPORT_KINDS = {"sales": "paid", "vouchers": "voucher"}


def ticket_total(screening, kind):
    return sum(sale["qty"] for sale in screening["sales"] if sale["kind"] == kind)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", choices=REPORT_KINDS)
    parser.add_argument("file", type=Path)
    args = parser.parse_args()

    screenings = json.loads(args.file.read_text(encoding="utf-8"))
    kind = REPORT_KINDS[args.report]
    for screening in screenings:
        print(screening["hall"], ticket_total(screening, kind), sep="\t")


if __name__ == "__main__":
    main()
