from ledger import Entry, total


def test_total():
    assert total([Entry("food", 1.25), Entry("rent", 2.5)]) == 3.75
