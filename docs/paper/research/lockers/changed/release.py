def release(rows, site, number):
    result = []
    for row in rows:
        branch, locker, owner, active = row
        if branch == site and locker == number:
            row = (branch, locker, owner, False)
        result.append(row)
    return sorted(result, key=lambda row: row[1])
