In shop/cart.py, `cart_total` returns the total in dollars as a float, but `format_cents` in
shop/money.py divides by 100, so a $12.50 order prints as `$0.12` on receipts. Please change
`format_cents` so it formats a dollar amount (for example 12.5 becomes `$12.50`).
