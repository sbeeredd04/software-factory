"""Convert pottery deliveries into stock counts using the studio's local profiles."""

from typing import NamedTuple


class _Delivery(NamedTuple):
    count: int
    scale: int
    loose: int

    def units(self) -> int:
        return self.count * self.scale + self.loose


_STATIONS = ("shelf", "glaze", "dispatch")
_INSTALLED = {
    "north": {
        "inbound": {"stone": "units", "porcelain": "cartons"},
        "shelf": {"stone": "cartons", "porcelain": "cartons"},
        "glaze": {"stone": "cartons", "porcelain": "cartons"},
        "dispatch": {"stone": "cartons", "porcelain": "cartons"},
    },
    "south": {
        "inbound": {"stone": "cartons", "porcelain": "cartons"},
        "shelf": {"stone": "units", "porcelain": "cartons"},
        "glaze": {"stone": "units", "porcelain": "cartons"},
        "dispatch": {"stone": "units", "porcelain": "cartons"},
    },
}


def _profile(site: str, settings: dict, stage: str, clay: str) -> str:
    installed = _INSTALLED[site][stage][clay]
    choice = settings[stage][clay]
    if choice == "inherit":
        return installed
    if choice in ("cartons", "units"):
        return choice
    raise ValueError(f"Unknown profile {choice!r}")


def _read(delivery: _Delivery, profile: str) -> _Delivery:
    if profile == "units":
        return delivery._replace(scale=1)
    return delivery


def _display(delivery: _Delivery, profile: str) -> int:
    return _read(delivery, profile).units()


def stock(
    site: str,
    settings: dict,
    route: str,
    clay: str,
    boxes: int,
    size: int,
    loose: int,
) -> int:
    """Return the integer shown on one report for a valid delivery."""
    if route == "cartons":
        return boxes
    if route == "counter":
        # The local scanner has already counted each packed piece.
        direct = _Delivery(boxes * size, 1, loose)
        return _display(direct, _profile(site, settings, "dispatch", clay))
    if route != "inbound" and route not in _STATIONS:
        raise ValueError(f"Unknown route {route!r}")

    received = _read(
        _Delivery(boxes, size, loose),
        _profile(site, settings, "inbound", clay),
    )
    if route == "inbound":
        return received.units()
    return _display(received, _profile(site, settings, route, clay))
