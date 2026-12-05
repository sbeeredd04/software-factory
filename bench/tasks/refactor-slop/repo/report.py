def sales_report(rows: list[dict]) -> str:
    lines = ["SALES"]
    total = 0.0
    for row in rows:
        amount = float(row["amount"])
        total += amount
        lines.append(f"{row['name']:<12}{amount:>10.2f}")
    lines.append(f"{'TOTAL':<12}{total:>10.2f}")
    return "\n".join(lines)


def refund_report(rows: list[dict]) -> str:
    lines = ["REFUNDS"]
    total = 0.0
    for row in rows:
        amount = float(row["amount"])
        total += amount
        lines.append(f"{row['name']:<12}{amount:>10.2f}")
    lines.append(f"{'TOTAL':<12}{total:>10.2f}")
    return "\n".join(lines)


def fee_report(rows: list[dict]) -> str:
    lines = ["FEES"]
    total = 0.0
    for row in rows:
        amount = float(row["amount"])
        total += amount
        lines.append(f"{row['name']:<12}{amount:>10.2f}")
    lines.append(f"{'TOTAL':<12}{total:>10.2f}")
    return "\n".join(lines)
