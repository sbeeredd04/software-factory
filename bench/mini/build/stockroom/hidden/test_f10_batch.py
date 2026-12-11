"""F10: batch import."""
import pytest

import stockroom as sr

pytestmark = pytest.mark.feature("F10")

GOOD = """# Monday delivery
receive, BOLT-10, 40, MAIN

receive,NUT-10,100,ANNEX
ship,BOLT-10,5,MAIN
transfer,BOLT-10,10,MAIN,ANNEX
"""


def test_applies_every_line(stocked):
    assert stocked.import_batch(GOOD) == 4
    assert stocked.locations("BOLT-10") == {"ANNEX": 10, "MAIN": 25}
    assert stocked.on_hand("NUT-10", "ANNEX") == 100


def test_failure_changes_nothing_and_names_the_line(stocked):
    assert issubclass(sr.BatchError, sr.StockError)
    stocked.receive("LAMP-3", 1)
    text = GOOD + "ship,LAMP-3,2,MAIN\n"
    with pytest.raises(sr.BatchError) as info:
        stocked.import_batch(text)
    assert info.value.line == 7
    assert stocked.on_hand("BOLT-10") == 0
    assert stocked.on_hand("NUT-10") == 0
    assert stocked.on_hand("LAMP-3") == 1


@pytest.mark.parametrize("bad", ["sell,BOLT-10,1,MAIN", "receive,NOPE-1,1,MAIN", "receive,BOLT-10,x,MAIN",
                                 "receive,BOLT-10,0,MAIN", "transfer,BOLT-10,1,MAIN", "receive,BOLT-10,1,"])
def test_bad_lines(stocked, bad):
    with pytest.raises(sr.BatchError) as info:
        stocked.import_batch("receive,BOLT-10,1,MAIN\n" + bad + "\n")
    assert info.value.line == 2
    assert stocked.on_hand("BOLT-10") == 0


def test_empty_batch(stocked):
    assert stocked.import_batch("# nothing today\n\n") == 0
