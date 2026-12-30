"""Dispatch plan statistics."""

from .plan import build_plan
from .summary import summarize


def route(manifest):
    plan = build_plan(manifest)
    return summarize(plan)
