"""F1: staff list."""
import pytest

pytestmark = pytest.mark.feature("F1")


def test_person_lookup(plan):
    plan.add_person("Ana", roles=["till", "bakery"], max_hours=24)
    assert plan.person("Ana") == {"name": "Ana", "roles": ["bakery", "till"], "max_hours": 24}


def test_defaults(plan):
    plan.add_person("Bo")
    assert plan.person("Bo") == {"name": "Bo", "roles": [], "max_hours": 40}


def test_people_sorted(team):
    assert team.people() == ["Ana", "Bo", "Cy"]


def test_duplicate_name_refused(team):
    with pytest.raises(ValueError):
        team.add_person("Ana")


@pytest.mark.parametrize("name,max_hours", [(" ", 40), ("Dee", 0), ("Dee", -5), ("Dee", True), ("Dee", "40")])
def test_bad_person_refused(plan, name, max_hours):
    with pytest.raises(ValueError):
        plan.add_person(name, max_hours=max_hours)
    assert plan.people() == []


def test_unknown_person(plan):
    with pytest.raises(KeyError):
        plan.person("Zed")
