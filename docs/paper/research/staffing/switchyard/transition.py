"""Pure transitions and independent watch decisions for Switchyard."""

from copy import deepcopy


def advance(before, event):
    """Apply one raw event, preserving receipt history on the selected ticket."""
    after = deepcopy(before)
    kind = event["kind"]
    if kind == "job":
        if event["ticket"] == before["ticket"]:
            code = event["exit"]
            after["history"].append({
                "event": "job",
                "detail": {
                    "job": event["job"],
                    "state": "finished" if code == 0 else "failed",
                    "exit_code": code,
                },
            })
    elif kind == "links":
        after["links"] = deepcopy(event["links"])
    elif kind == "note":
        if event["criterion"] == "watch" and event["text"] not in after["notes"]:
            after["notes"].append(event["text"])
    elif kind == "source":
        after["content"] = event["content"]
    elif kind != "idle":
        raise ValueError(f"Unknown event kind {kind!r}")
    return after


def _observe(state):
    """Return aggregate status and distinct watched receipts keyed by current job."""
    links = state["links"]
    outcomes = {job: set() for job in links.get("watch", [])}
    if not links.get("complete") or not outcomes:
        return "unknown", None

    started = set()
    for item in state["history"]:
        if item["event"] != "job":
            continue
        receipt = item["detail"]
        job = receipt["job"]
        if job not in outcomes:
            continue
        if receipt["state"] == "started":
            started.add(job)
        elif receipt["state"] in ("finished", "failed"):
            outcomes[job].add(receipt["exit_code"])

    if started != outcomes.keys() or any(len(codes) > 1 for codes in outcomes.values()):
        return "unknown", None
    if any(1 in codes for codes in outcomes.values()):
        return "failed", outcomes
    if all(outcomes.values()):
        return "passed", outcomes
    return "pending", outcomes


def status(state):
    return _observe(state)[0]


def oracle(before, after):
    current, outcomes = _observe(after)
    if current == "unknown":
        action = "hold"
    elif (
        (current, outcomes) != _observe(before)
        or after["notes"] != before["notes"]
        or after["content"] != before["content"]
    ):
        action = "check"
    else:
        action = "keep"
    return {"action": action, "status": current}
