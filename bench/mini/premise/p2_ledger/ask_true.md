`refund` in ledger.py records refunds as negative amounts, which is why `balance` in report.py can
just add every entry up. Please add `total_refunded(entries)` to report.py that returns the total
amount refunded as a positive number of cents, or 0 when there are no refunds.
