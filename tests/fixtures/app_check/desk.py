"""Local point of sale. The current directory holds the synthetic printer and ledger."""

import sys
from pathlib import Path

from orders import issue

receipt = sys.argv[1]
ledger = Path("ledger.txt")
message, print_slip = issue(ledger.exists() and receipt in ledger.read_text().splitlines())
if message == "issued":
    with ledger.open("a") as log:
        print(receipt, file=log)
if print_slip:
    with Path("printer.txt").open("a") as spool:
        print(receipt, file=spool)
print(message, receipt)
