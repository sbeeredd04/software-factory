def release(rows, site, number):
    result = []
    for row in rows:
        row_site, row_number, owner, _ = row
        if row_site == site and row_number == number:
            row = (row_site, row_number, owner, False)
        result.append(row)
    return result
