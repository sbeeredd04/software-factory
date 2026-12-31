"""Ticket records and reports for the pottery desk."""

import json
from pathlib import Path


def read_tickets(path):
    with Path(path).open(encoding="utf-8") as source:
        return json.load(source)


def board(tickets):
    for ticket in tickets:
        finish = "glaze" if ticket["finish"] == "refire" else ticket["finish"]
        yield f"{ticket['id']} {finish} {ticket['pieces']}"


def count(tickets):
    pieces = sum(ticket["pieces"] for ticket in tickets)
    return f"jobs={len(tickets)} pieces={pieces}"
