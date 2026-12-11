"""Fixtures for the shiftplan acceptance tests. Only the public contract in spec.md is used.

Calendar used below: 2026-03-02 is a Monday; 2026-03-02..2026-03-08 is one Monday-to-Sunday
week and 2026-03-09 starts the next.
"""
import pytest


@pytest.fixture
def plan():
    from shiftplan import Planner

    return Planner()


@pytest.fixture
def team(plan):
    """Ana covers till; Bo covers nothing in particular; Cy covers till and forklift."""
    plan.add_person("Ana", roles=["till"])
    plan.add_person("Bo")
    plan.add_person("Cy", roles=["till", "forklift"])
    return plan


def reason_of(call):
    """Run a placement expected to be refused; return its reason."""
    from shiftplan import AssignmentError

    with pytest.raises(AssignmentError) as info:
        call()
    return info.value.reason
