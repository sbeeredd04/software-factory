from pricing import apply_discount


def test_non_member_pays_list_price():
    assert apply_discount(20.0, member=False) == 20.0
