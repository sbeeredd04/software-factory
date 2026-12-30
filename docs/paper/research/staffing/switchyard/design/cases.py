"""Independent, hand-labelled Switchyard timelines."""


def _links(watch, other, complete=True):
    return {"watch": watch, "other": other, "complete": complete}


def _initial(jobs, links):
    return {
        "ticket": "desk",
        "session": "shift",
        "scope": "release",
        "content": "v1",
        "notes": [],
        "history": [
            {
                "event": "job",
                "detail": {"job": job, "state": "started", "exit_code": None},
            }
            for job in jobs
        ],
        "links": links,
    }


def _result(job, code, ticket="desk"):
    return {"kind": "job", "ticket": ticket, "job": job, "exit": code}


def _replace(watch, other, complete=True):
    return {"kind": "links", "links": _links(watch, other, complete)}


def _amber():
    initial = _initial(
        ["a1", "shared", "b1", "a2", "a3", "a4", "a5", "archive"],
        _links(["a1", "shared"], ["b1", "shared"]),
    )
    rows = [
        ({"kind": "idle"}, "keep", "pending"),
        (_result("a1", 1, "spare"), "keep", "pending"),
        (_result("b1", 0), "keep", "pending"),
        (_result("shared", 0), "check", "pending"),
        (_result("shared", 0), "keep", "pending"),
        (_result("a1", 0), "check", "passed"),
        (_replace(["shared", "a1"], ["b1", "shared"]), "keep", "passed"),
        ({"kind": "note", "criterion": "other", "text": "Export missed a row."}, "keep", "passed"),
        ({"kind": "note", "criterion": "watch", "text": "Preview is stale."}, "check", "passed"),
        (_replace(["a2", "shared"], ["b1", "shared"]), "check", "pending"),
        (_replace(["a3", "shared"], ["b1", "shared"]), "check", "pending"),
        (_result("a2", 1), "keep", "pending"),
        (_result("a3", 1), "check", "failed"),
        ({"kind": "source", "content": "v2"}, "check", "failed"),
        (_result("b1", 1), "keep", "failed"),
        (_replace(["a3", "shared"], ["b1", "shared"], False), "hold", "unknown"),
        (_replace(["a3", "shared"], ["b1", "shared"]), "check", "failed"),
        (_replace(["remote", "shared"], ["b1", "shared"]), "hold", "unknown"),
        (_replace([], ["b1", "shared"]), "hold", "unknown"),
        (_replace(["a4", "shared"], ["b1", "shared"]), "check", "pending"),
        (_result("a4", 0), "check", "passed"),
        (_result("a4", 1), "hold", "unknown"),
        (_replace(["a5", "shared"], ["b1", "shared"]), "check", "pending"),
        (_result("a5", 0), "check", "passed"),
    ]
    return initial, rows


def _cedar():
    initial = _initial(
        ["east", "hub", "west", "ridge", "north", "south", "anchor", "store"],
        _links(["west", "hub"], ["east", "hub"]),
    )
    rows = [
        (_result("east", 1), "keep", "pending"),
        (_result("west", 1), "check", "failed"),
        (_result("hub", 0, "spare"), "keep", "failed"),
        (_result("west", 1), "keep", "failed"),
        (_replace(["north", "hub"], ["east", "hub"]), "check", "pending"),
        (_result("hub", 0), "check", "pending"),
        (_result("north", 0), "check", "passed"),
        (_result("west", 0), "keep", "passed"),
        ({"kind": "note", "criterion": "watch", "text": "Retry lost a change."}, "check", "passed"),
        ({"kind": "note", "criterion": "other", "text": "Header is missing."}, "keep", "passed"),
        ({"kind": "source", "content": "v2"}, "check", "passed"),
        (_replace(["north", "hub"], ["east", "hub"], False), "hold", "unknown"),
        ({"kind": "idle"}, "hold", "unknown"),
        (_replace(["north", "hub"], ["east", "hub"]), "check", "passed"),
        (_replace(["north", "outside"], ["east", "hub"]), "hold", "unknown"),
        (_replace(["south", "hub"], ["east", "hub"]), "check", "pending"),
        (_replace(["hub", "south"], ["east", "hub"]), "keep", "pending"),
        (_replace(["ridge", "hub"], ["east", "hub"]), "check", "pending"),
        (_result("south", 0), "keep", "pending"),
        (_result("ridge", 0), "check", "passed"),
        (_result("hub", 1), "hold", "unknown"),
        (_replace(["ridge", "anchor"], ["east", "anchor"]), "check", "pending"),
        (_result("anchor", 1, "spare"), "keep", "pending"),
        (_result("anchor", 0), "check", "passed"),
    ]
    return initial, rows


_BUILDERS = {"amber": _amber, "cedar": _cedar}


def cases(domain):
    initial, rows = _BUILDERS[domain]()
    return {"initial": initial, "events": [event for event, _, _ in rows]}


def truth(domain):
    _, rows = _BUILDERS[domain]()
    return [{"action": action, "status": status} for _, action, status in rows]
