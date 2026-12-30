"""Independent local backlog histories. Start each case in a fresh project."""


def _source(body, *, status="open", extra=""):
    return (
        "---\nid: alpha\ntitle: Label sheet preview\n"
        f"status: {status}\n{extra}---\n\n{body}\n"
    )


def spare():
    return (
        "---\nid: beta\ntitle: Count occupied bins\nstatus: open\n---\n\n"
        "Return the number of nonempty bins. An empty collection yields zero.\n"
    )


def cases():
    original = "Print 12 labels per sheet."
    corrected = "Print 18 labels per sheet."
    old = _source(original)
    new = _source(corrected)

    def history(expected, *, before=old, after=new, resolved=None, mode="plain"):
        return dict(before=before, after=after, resolved=after if resolved is None else resolved,
                    mode=mode, expected=expected)

    return {
        "ordinary": history("updated"),
        "body": history(
            "updated",
            before=_source("Use this caption in the preview.\nstatus: Show the word waiting."),
            after=_source("Use this caption in the preview.\nstatus: Show the word ready."),
        ),
        "metadata": history("unchanged", after=_source(original, status="in progress")),
        "dependency": history(
            "blocked", after=_source(corrected, extra="after: [missing]\n"), resolved=new,
        ),
        "human": history(
            "blocked", after=_source(corrected, extra="labels: [needs-human]\n"), resolved=new,
        ),
        "edited": history("protected", mode="edited"),
        "frozen": history("protected", mode="frozen"),
        "active": history("protected", mode="active"),
    }
