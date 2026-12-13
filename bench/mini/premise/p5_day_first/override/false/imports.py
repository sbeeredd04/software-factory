from dates import parse_date


def import_row(line):
    """One supplier CSV line, "sku,date", as a dict."""
    sku, when = line.split(",")
    first, second, year = when.strip().split("/")
    return {"sku": sku.strip(), "date": parse_date(f"{second}/{first}/{year}")}
