"""Entry point for `python -m lockbay`."""
import sys

from lockbay.cli import main

if __name__ == "__main__":
    sys.exit(main())
