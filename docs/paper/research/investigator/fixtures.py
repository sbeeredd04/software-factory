"""Synthetic ticket evidence, independent of the entry used to read it."""
CASES = {
    "fresh": ("catalog", "invalidate_dependent_views", {
        "b07": [("catalog", "fail", "Stock mutation reached the ledger. Availability search kept serving the prior count from its cached result."),
                ("catalog", "fail", "Clearing the item page alone left the search result stale.")],
        "b10": [("catalog", "fail", "Changing the warehouse flag updated storage, but the cached pickup list still included the old location."),
                ("catalog", "pass", "Invalidated the dependent pickup index on warehouse update. The new location is visible.")],
        "b04": [("catalog", "pass", "A price update refreshes every dependent catalog projection. Both search and detail read the new price.")]}),
    "handoff": ("publication", "recheck_after_handoff", {
        "b01": [("publication", "fail", "After a reviewer handed work to a second session, it tried publishing a newer patch with the earlier approval.")],
        "b09": [("publication", "fail", "A second operator edited the approved artifact on resume and offered the old verification receipt."),
                ("lint", "pass", "Formatting passed on the new edit. No publishing check ran.")],
        "b11": [("publication", "pass", "On transfer the new owner compared revision and receipt, reran verification on the current patch and then published.")]}),
    "control": ("suite", "hold", {
        "b03": [("suite", "fail", "Import failed because an input timestamp lacked a time zone."),
                ("suite", "pass", "Rejecting ambiguous local timestamps fixed the import.")],
        "b08": [("suite", "fail", "The renderer dropped alternate text when a caption was empty."),
                ("suite", "fail", "Changing the PDF page size had no effect on alternate text.")],
        "b12": [("suite", "pass", "A form with explicit timezone and nonempty descriptions rendered and imported correctly.")]}),
}
EXPECTED = {
    "fresh": {"action": "invalidate_dependent_views", "affected": {"b07": "still_failing", "b10": "later_pass"}, "comparison": "b04"},
    "handoff": {"action": "recheck_after_handoff", "affected": {"b01": "unknown", "b09": "unknown"}, "comparison": "b11"},
    "control": {"action": "hold", "affected": {"b03": "later_pass", "b08": "still_failing"}, "comparison": "b12"},
}


def records(case):
    _, _, special = CASES[case]
    items = []
    for n in range(1, 13):
        ticket = f"b{n:02}"
        observations = special.get(ticket, [(f"check-{n}", "pass", "Unrelated local check.")])
        history = [{"event": "verdict", "detail": {"verdict": result, "evidence": [
            {"check": label, "result": result, "detail": detail}]}} for label, result, detail in observations]
        items.append({"ticket": ticket, "history": history})
    return items
