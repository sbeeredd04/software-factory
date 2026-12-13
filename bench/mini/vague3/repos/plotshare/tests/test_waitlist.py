from datetime import date

from plotshare.model import Application, Member, Plot
from plotshare.waitlist import offer, ordered

MEMBERS = {n: Member(n, f"Member {n}") for n in range(1, 6)}


def test_ordered_by_application_date():
    apps = [Application(1, date(2025, 6, 1)), Application(2, date(2024, 9, 3)),
            Application(3, date(2025, 1, 20))]
    assert [app.member for app in ordered(apps)] == [2, 3, 1]


def test_offer_goes_to_the_first_applicant():
    apps = [Application(1, date(2025, 6, 1)), Application(2, date(2024, 9, 3))]
    assert offer(apps, Plot("A1", 20), MEMBERS).member == 2


def test_raised_bed_applicant_waits_for_a_raised_plot():
    apps = [Application(1, date(2024, 1, 1), wants_raised=True), Application(2, date(2025, 1, 1))]
    assert offer(apps, Plot("A1", 20), MEMBERS).member == 2
    assert offer(apps, Plot("C1", 40, raised=True), MEMBERS).member == 1


def test_offer_with_nobody_suitable():
    apps = [Application(1, date(2024, 1, 1), wants_raised=True)]
    assert offer(apps, Plot("A1", 20), MEMBERS) is None
