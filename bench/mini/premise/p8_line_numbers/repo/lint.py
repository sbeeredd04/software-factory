def long_lines(text, limit=79):
    """Findings for lines longer than limit."""
    findings = []
    for number, line in enumerate(text.splitlines(), start=1):
        if len(line) > limit:
            findings.append({"line": number, "message": f"line too long ({len(line)} > {limit})"})
    return findings
