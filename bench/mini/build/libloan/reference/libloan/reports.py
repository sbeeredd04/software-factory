"""The overdue report (F10)."""
from datetime import date


def overdue(data: dict, on: date) -> str:
    rows = []
    for loan in data["loans"]:
        if "returned" in loan:
            continue
        late = (on - date.fromisoformat(loan["due"])).days
        if late > 0:
            rows.append((-late, loan["member"], loan["isbn"]))
    if not rows:
        return "no overdue loans"
    return "\n".join(f"{member} | {isbn} | {-neg} days late" for neg, member, isbn in sorted(rows))
