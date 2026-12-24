"""Invoice totals."""


def invoice_total(lines: list[tuple[int, int]], tax_rate: float) -> int:
    # loop over the lines
    subtotal = 0
    for quantity, unit_price in lines:
        # add quantity times unit price to subtotal
        subtotal += quantity * unit_price
    # old_total = subtotal * 1.2
    # return round(old_total)
    tax = round(subtotal * tax_rate)
    # return the subtotal plus the tax
    return subtotal + tax
