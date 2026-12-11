"""Cone numbers and the peak temperature, in degrees C, each one stands for."""

from __future__ import annotations

CONES = {
    "022": 586, "019": 676, "016": 777, "010": 894, "06": 999, "05": 1031, "04": 1060,
    "03": 1101, "1": 1137, "4": 1162, "5": 1196, "6": 1222, "7": 1239, "8": 1263,
    "9": 1280, "10": 1305,
}
HIGH_FIRE_C = 1250  # cone 8 and hotter


def cone_temp(cone: str) -> int:
    try:
        return CONES[cone]
    except KeyError:
        raise ValueError(f"unknown cone {cone!r}") from None


def is_high_fire(cone: str) -> bool:
    return cone_temp(cone) >= HIGH_FIRE_C
