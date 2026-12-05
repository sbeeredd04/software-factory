def _report(title: str, rows: list[dict]) -> str:
    lines = [title]
    total = 0.0
    for row in rows:
        amount = float(row["amount"])
        total += amount
        lines.append(f"{row['name']:<12}{amount:>10.2f}")
    lines.append(f"{'TOTAL':<12}{total:>10.2f}")
    return "\n".join(lines)


def sales_report(rows: list[dict]) -> str:
    return _report("SALES", rows)


def refund_report(rows: list[dict]) -> str:
    return _report("REFUNDS", rows)


def fee_report(rows: list[dict]) -> str:
    return _report("FEES", rows)
