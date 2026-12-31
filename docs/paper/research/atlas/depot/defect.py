def receipt(rows):
    return f"lots={len(rows)} crates={sum(row['quantity'] for row in rows)}"
