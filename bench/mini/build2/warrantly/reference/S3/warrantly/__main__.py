"""Run the command line: python -m warrantly ..."""
import sys

from warrantly.cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
