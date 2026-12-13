"""Read and write the JSON Lines log."""

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from hivelog.models import DEFAULT_SAMPLE, Harvest, Inspection


@dataclass
class Log:
    inspections: list | None = None
    harvests: list | None = None

    def __post_init__(self):
        self.inspections = [] if self.inspections is None else self.inspections
        self.harvests = [] if self.harvests is None else self.harvests


def inspection_from(data: dict) -> Inspection:
    return Inspection(
        hive=data["hive"],
        day=date.fromisoformat(data["date"]),
        frames_brood=int(data["frames_brood"]),
        queen_seen=bool(data["queen_seen"]),
        queen_cells=int(data.get("queen_cells", 0)),
        mites=int(data.get("mites", 0)),
        sample_bees=int(data.get("sample_bees", DEFAULT_SAMPLE)),
        temper=data.get("temper", "calm"),
        notes=data.get("notes", ""),
    )


def harvest_from(data: dict) -> Harvest:
    return Harvest(data["hive"], date.fromisoformat(data["date"]), float(data["kg"]))


def parse_lines(lines) -> Log:
    """Build a Log from JSON Lines text. Blank lines are skipped."""
    log = Log()
    for number, raw in enumerate(lines, 1):
        if not raw.strip():
            continue
        data = json.loads(raw)
        kind = data.get("type")
        if kind == "inspection":
            log.inspections.append(inspection_from(data))
        elif kind == "harvest":
            log.harvests.append(harvest_from(data))
        else:
            raise ValueError(f"line {number}: unknown record type {kind!r}")
    return log


def load_log(path) -> Log:
    """Read a log file. A missing file is an empty log."""
    file = Path(path)
    if not file.exists():
        return Log()
    return parse_lines(file.read_text(encoding="utf-8").splitlines())


def record_to_json(record) -> str:
    if isinstance(record, Inspection):
        data = {"type": "inspection", "hive": record.hive, "date": record.day.isoformat(),
                "frames_brood": record.frames_brood, "queen_seen": record.queen_seen,
                "queen_cells": record.queen_cells, "mites": record.mites,
                "sample_bees": record.sample_bees, "temper": record.temper,
                "notes": record.notes}
    else:
        data = {"type": "harvest", "hive": record.hive, "date": record.day.isoformat(),
                "kg": record.kg}
    return json.dumps(data)


def append_record(path, record) -> None:
    with Path(path).open("a", encoding="utf-8") as handle:
        handle.write(record_to_json(record) + "\n")
