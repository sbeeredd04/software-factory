"""Run the desk command line: python -m tallyclub --db FILE COMMAND ..."""
import sys

from tallyclub.cli import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
