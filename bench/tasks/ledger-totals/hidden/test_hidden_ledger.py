from ledger import Entry, total, total_by_category


def test_empty():
    assert total_by_category([]) == {}


def test_normalises_keys():
    got = total_by_category([Entry(" Food", 1.0), Entry("food ", 2.0), Entry("FOOD", 0.5)])
    assert got == {"food": 3.5}


def test_rounds_each_total():
    got = total_by_category([Entry("a", 0.1), Entry("a", 0.2), Entry("b", 1.005)])
    assert got["a"] == 0.3
    assert got["b"] == round(1.005, 2)


def test_total_unchanged():
    assert total([Entry("x", 1.111), Entry("y", 2.222)]) == 3.33
