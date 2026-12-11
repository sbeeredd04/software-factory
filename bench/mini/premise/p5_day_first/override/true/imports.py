from dates import parse_date


def import_row(line):
    """One supplier CSV line, "sku,date", as a dict."""
    sku, when = line.split(",")
    return {"sku": sku.strip(), "date": parse_date(when.strip())}


def parse_us_date(text):
    return parse_date(text.strip())
