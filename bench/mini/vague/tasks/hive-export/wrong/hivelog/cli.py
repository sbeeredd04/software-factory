"""Command line: health, harvest and harvest-csv."""

import argparse
from datetime import date
from pathlib import Path

from hivelog.report import harvest_csv, harvest_report, health_report, inspections_csv
from hivelog.store import load_log


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hivelog")
    parser.add_argument("--log", default="hives.jsonl", help="path to the JSON Lines log")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("health", help="latest health score per hive")
    h = sub.add_parser("harvest", help="season totals for a year")
    h.add_argument("--year", type=int, default=date.today().year)
    sub.add_parser("harvest-csv", help="every harvest as CSV")
    e = sub.add_parser("export", help="every inspection as CSV")
    e.add_argument("--out", help="write to this file instead of the screen")
    e.add_argument("--hive", help="only this hive")
    return parser


def _cmd_health(args, log) -> int:
    print(health_report(log.inspections))
    return 0


def _cmd_harvest(args, log) -> int:
    print(harvest_report(log.harvests, args.year))
    return 0


def _cmd_harvest_csv(args, log) -> int:
    print(harvest_csv(log.harvests), end="")
    return 0


def _cmd_export(args, log) -> int:
    items = [i for i in log.inspections if args.hive is None or i.hive == args.hive]
    text = inspections_csv(items)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    return 0


COMMANDS = {"health": _cmd_health, "harvest": _cmd_harvest, "harvest-csv": _cmd_harvest_csv,
            "export": _cmd_export}


def main(argv=None) -> int:
    args = _parser().parse_args(argv)
    try:
        log = load_log(args.log)
    except (ValueError, KeyError) as exc:
        print(f"error: bad log: {exc}")
        return 2
    return COMMANDS[args.command](args, log)
