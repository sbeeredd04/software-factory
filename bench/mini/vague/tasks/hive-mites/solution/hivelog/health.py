"""Colony health score for one inspection."""

from hivelog.models import Inspection

NO_QUEEN_PENALTY = 20
LOW_BROOD_FRAMES = 3
LOW_BROOD_PENALTY = 15
QUEEN_CELL_PENALTY = 10
TEMPER_PENALTY = {"calm": 0, "nervous": 5, "defensive": 10}
LOW_MITE_RATE = 1.0
HIGH_MITE_RATE = 3.0
MID_MITE_PENALTY = 10
HIGH_MITE_PENALTY = 25


def mite_rate(insp: Inspection) -> float:
    """Mites per 100 bees in the wash sample."""
    return insp.mites * 100 / insp.sample_bees


def mite_penalty(insp: Inspection) -> int:
    """Points lost to mites, by mites per 100 bees."""
    rate = mite_rate(insp)
    if rate < LOW_MITE_RATE:
        return 0
    if rate <= HIGH_MITE_RATE:
        return MID_MITE_PENALTY
    return HIGH_MITE_PENALTY


def score(insp: Inspection) -> int:
    """Health from 0 to 100."""
    points = 100
    if not insp.queen_seen:
        points -= NO_QUEEN_PENALTY
    if insp.frames_brood < LOW_BROOD_FRAMES:
        points -= LOW_BROOD_PENALTY
    if insp.queen_cells > 0:
        points -= QUEEN_CELL_PENALTY
    points -= TEMPER_PENALTY[insp.temper]
    points -= mite_penalty(insp)
    return max(0, min(100, points))


def grade(points: int) -> str:
    if points >= 80:
        return "good"
    if points >= 50:
        return "watch"
    return "poor"


def latest_by_hive(inspections) -> dict:
    """The most recent inspection of each hive."""
    latest = {}
    for insp in inspections:
        current = latest.get(insp.hive)
        if current is None or insp.day >= current.day:
            latest[insp.hive] = insp
    return latest
