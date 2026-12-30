"""Plain-text export of notebook fields."""


def _verbatim(value):
    return value.strip()


def _inline(value):
    return " ".join(value.split())


def _heading(value):
    return "## " + _verbatim(value)


def _credit(value):
    return "By " + _verbatim(value)


def _excerpt(value):
    return "> " + _verbatim(value)


def _keyword(value):
    return _inline(value).lower()


def _tag(value):
    name = _verbatim(value).lower()
    return "#" + name.replace("_", "-", 1)


_FORMATTERS = {
    "heading": _heading,
    "credit": _credit,
    "excerpt": _excerpt,
    "keyword": _keyword,
    "sample": _verbatim,
    "tag": _tag,
}


def render(field, value):
    """Render one notebook field for export."""
    return _FORMATTERS[field](value)
