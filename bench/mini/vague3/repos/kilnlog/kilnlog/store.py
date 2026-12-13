"""Read and write the studio's CSV files (see README, Data)."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from kilnlog.bookings import Booking
from kilnlog.firings import Firing, standard_firing
from kilnlog.money import money, parse_money

FIRING_COLUMNS = ("id", "kiln", "kind", "cone", "start")
BOOKING_COLUMNS = ("id", "firing", "member", "half_shelves", "fee", "cancelled", "refund")


def _read(path: Path, columns: tuple[str, ...]) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing = [name for name in columns if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path.name}: missing columns {missing}")
        return list(reader)


def load_firings(folder: Path) -> dict[str, Firing]:
    """Firings by id, in start order."""
    rows = _read(Path(folder) / "firings.csv", FIRING_COLUMNS)
    firings = [standard_firing(r["id"], r["kiln"], r["kind"], r["cone"],
                               datetime.fromisoformat(r["start"])) for r in rows]
    return {f.id: f for f in sorted(firings, key=lambda f: f.start)}


def load_bookings(folder: Path) -> list[Booking]:
    rows = _read(Path(folder) / "bookings.csv", BOOKING_COLUMNS)
    return [Booking(r["id"], r["firing"], r["member"], int(r["half_shelves"]),
                    parse_money(r["fee"]), r["cancelled"].strip().lower() == "yes",
                    parse_money(r["refund"] or "0")) for r in rows]


def save_bookings(folder: Path, bookings: list[Booking]) -> None:
    with (Path(folder) / "bookings.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(BOOKING_COLUMNS)
        for b in bookings:
            writer.writerow([b.id, b.firing, b.member, b.half_shelves, money(b.fee_cents),
                             "yes" if b.cancelled else "no", money(b.refund_cents)])
