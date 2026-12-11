from ferryfare.fares import quote
from ferryfare.tickets import format_ticket, money, ticket_code


def test_money():
    assert money(1250) == "12.50"
    assert money(-5) == "-0.05"


def test_ticket_code_return():
    q = quote("GUL", "OSP", ["adult", "child"], return_trip=True)
    assert ticket_code(q) == "GUL-OSP-2P-R"


def test_format_has_every_line():
    q = quote("HAV", "GUL", ["adult"], card=True)
    text = format_ticket(q)
    assert "islander card" in text
    assert "-0.55" in text
    assert text.splitlines()[-2].strip().startswith("total")
