"""Print a report for a studio queue."""

import argparse

import studio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", choices=("board", "count"))
    parser.add_argument("file")
    args = parser.parse_args()
    tickets = studio.read_tickets(args.file)
    if args.report == "board":
        for line in studio.board(tickets):
            print(line)
    else:
        print(studio.count(tickets))


if __name__ == "__main__":
    main()
