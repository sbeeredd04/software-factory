from ferryfare.cli import main
from ferryfare.fares import passenger_kind, percent_of, quote, single_fare
from ferryfare.tickets import money


# req: R01
def test_senior_single_fare_is_forty_percent_off():
    assert single_fare("senior", 1) == 330


# req: R01
def test_senior_quote_total():
    assert quote("HAV", "GUL", ["senior", "senior"]).total_cents == 660


# req: R02
def test_sixty_four_is_adult():
    assert passenger_kind(64) == "adult"


# req: R02
def test_sixty_five_is_senior():
    assert passenger_kind(65) == "senior"


# req: R03
def test_senior_label_shows_percent():
    pct = (550 - single_fare("senior", 1)) * 100 // 550
    q = quote("HAV", "GUL", ["senior", "senior"])
    assert q.lines[0].label == f"2 x senior ({pct}% off)"


# req: R04
def test_adult_fare_unchanged():
    assert single_fare("adult", 2) == 900


# req: R04
def test_child_fare_unchanged():
    assert single_fare("child", 2) == 450


# req: R05
def test_card_on_senior_quote():
    fare = single_fare("senior", 1)
    assert quote("HAV", "GUL", ["senior"], card=True).total_cents == fare - percent_of(fare, 10)


# req: R06
def test_return_on_senior_quote():
    fare = single_fare("senior", 1)
    total = quote("HAV", "GUL", ["senior"], return_trip=True).total_cents
    assert total == fare + percent_of(fare, 80)


# req: R07
def test_cli_prints_senior_fare(capsys):
    assert main(["quote", "HAV", "TAR", "--senior", "1"]) == 0
    out = capsys.readouterr().out
    assert money(single_fare("senior", 2)) in out


# req: R08
def test_young_age_bands_unchanged():
    assert [passenger_kind(age) for age in (1, 2, 11, 12)] == ["infant", "child", "child", "adult"]
