import sys

from reports import report


def main(args):
    if args == ["stamp"]:
        print("Bindery")
        return

    product, name, quantity = args
    copies = int(quantity)
    if not 1 <= copies <= 40:
        raise SystemExit("Expected 1 to 40 copies")
    print(report(product, name, copies))


if __name__ == "__main__":
    main(sys.argv[1:])
