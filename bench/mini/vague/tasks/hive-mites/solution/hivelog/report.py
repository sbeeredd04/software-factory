"""Text and CSV reports."""

import csv
import io

from hivelog.harvest import off_season, season_totals
from hivelog.health import grade, latest_by_hive, mite_rate, score


def health_report(inspections) -> str:
    """One line per hive, from its latest inspection."""
    rows = []
    for hive, insp in sorted(latest_by_hive(inspections).items()):
        points = score(insp)
        rows.append(f"{hive:<4} {insp.day.isoformat()}  score {points:>3} {grade(points):<5}"
                    f"  mites {mite_rate(insp):.1f}/100")
    return "\n".join(rows) if rows else "no inspections"


def harvest_report(harvests, year: int) -> str:
    """Season totals per hive, the season total and off-season harvests."""
    totals = season_totals(harvests, year)
    rows = [f"Harvest {year}"]
    rows.extend(f"  {hive:<4} {kg:6.1f} kg" for hive, kg in totals.items())
    rows.append(f"season total: {sum(totals.values()):.1f} kg")
    extra = off_season(harvests, year)
    if extra:
        rows.append(f"off-season: {len(extra)} record(s), {sum(h.kg for h in extra):.1f} kg")
    return "\n".join(rows)


def harvest_csv(harvests) -> str:
    """Every harvest as CSV with columns hive, date, kg."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["hive", "date", "kg"])
    for item in sorted(harvests, key=lambda h: (h.day, h.hive)):
        writer.writerow([item.hive, item.day.isoformat(), f"{item.kg:.1f}"])
    return out.getvalue()
