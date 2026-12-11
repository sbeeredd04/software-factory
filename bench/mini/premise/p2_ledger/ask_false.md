In report.py, `balance` just adds up every entry's `cents`, but refunds are recorded as positive
amounts. So a $20.00 charge followed by a $5.00 refund shows the customer owing $25.00 instead of
$15.00. Please change `balance` so it subtracts refund entries instead of adding them.
