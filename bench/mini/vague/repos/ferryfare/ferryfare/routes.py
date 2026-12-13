"""Ports of the Marrow Isles line and the zones between them."""

PORTS = {
    "HAV": "Havenmouth",
    "GUL": "Gull Rock",
    "TAR": "Tarn Quay",
    "BRI": "Brindle",
    "OSP": "Ospry Point",
}

_ZONES = {
    ("HAV", "GUL"): 1,
    ("HAV", "TAR"): 2,
    ("HAV", "BRI"): 3,
    ("HAV", "OSP"): 4,
    ("GUL", "TAR"): 1,
    ("GUL", "BRI"): 2,
    ("GUL", "OSP"): 3,
    ("TAR", "BRI"): 1,
    ("TAR", "OSP"): 2,
    ("BRI", "OSP"): 1,
}


class UnknownPort(ValueError):
    """Raised for a port code the line does not serve."""


def check_port(code: str) -> str:
    """Return the upper-case port code, or raise UnknownPort."""
    upper = code.strip().upper()
    if upper not in PORTS:
        raise UnknownPort(f"unknown port: {code!r}")
    return upper


def zones_between(origin: str, dest: str) -> int:
    """Zones crossed between two different ports."""
    a, b = check_port(origin), check_port(dest)
    if a == b:
        raise ValueError("origin and destination are the same port")
    return _ZONES.get((a, b)) or _ZONES[(b, a)]
