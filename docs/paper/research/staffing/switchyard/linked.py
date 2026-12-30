"""Compare two ticket snapshots for one watched requirement, entirely in memory."""


def _id(value):
    return (isinstance(value, str) and 0 < len(value) <= 20
            and value.lower() == value and not any(c.isspace() for c in value))


def _current(snapshot):
    """Return one pending or terminal outcome per current input, or None if uncertain."""
    links = snapshot.get("links")
    if not isinstance(links, dict) or links.get("complete") is not True:
        return None
    watch = links.get("watch")
    if not isinstance(watch, list) or not watch or not all(map(_id, watch)):
        return None
    watched = set(watch)
    outcomes = {}
    for record in snapshot["history"]:
        if record["event"] != "job":
            continue
        detail = record["detail"]
        job = detail["job"]
        if job not in watched:
            continue
        state, code = detail["state"], detail.get("exit_code")
        if state == "started":
            if job in outcomes or code is not None:
                return None
        elif (job not in outcomes or type(code) is not int or code not in (0, 1)
              or state != ("finished" if code == 0 else "failed")
              or outcomes[job] not in (None, code)):
            return None
        outcomes[job] = code
    return outcomes if outcomes.keys() == watched else None


def compare(before, after):
    """Describe new watched evidence. The caller owns any decision to refresh."""
    unknown = {"schema": 1, "signal": "unknown", "changes": []}
    try:
        for key in ("ticket", "session", "scope"):
            if not before[key] or before[key] != after[key]:
                return unknown
        old, new = before["history"], after["history"]
        if not isinstance(old, list) or not isinstance(new, list) or new[:len(old)] != old:
            return unknown
        if any(e["event"] in {"claimed", "released", "taken_over"} for e in new[len(old):]):
            return unknown
        if not before["content"] or not after["content"]:
            return unknown
        if not isinstance(before["notes"], list) or not isinstance(after["notes"], list):
            return unknown
        previous_notes, notes = set(before["notes"]), set(after["notes"])
        if not previous_notes <= notes:
            return unknown

        current = _current(after)
        if current is None:
            return unknown
        previous = _current(before)
        changes = []
        if previous is not None and any(previous[job] != current[job]
                                        for job in previous.keys() & current.keys()):
            changes.append("reported_job_result")
        if (previous is None or previous.keys() != current.keys()
                or before["content"] != after["content"]):
            changes.append("change_to_check")
        if notes - previous_notes:
            changes.append("reported_investigation")
        return {"schema": 1, "signal": changes[0] if changes else "no_new_evidence",
                "changes": changes}
    except (KeyError, TypeError, AttributeError, ValueError):
        return unknown
