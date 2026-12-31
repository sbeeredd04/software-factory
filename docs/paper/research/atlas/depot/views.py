def receipt(rows):
    crates = sum(row["quantity"] for row in rows if row["status"] == "ready")
    return f"lots={len(rows)} crates={crates}"
