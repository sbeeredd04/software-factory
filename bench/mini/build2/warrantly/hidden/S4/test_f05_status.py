"""F5: ticket status flow."""
import pytest

pytestmark = pytest.mark.feature("F5")


@pytest.fixture
def opened(shop):
    shop("sell", "S1", "KX1", "ann", "--on", "2026-03-15")
    shop("open", "S1", "--on", "2026-04-01")
    return shop


def test_full_flow(opened):
    assert opened("move", "T1", "diagnosed", "--on", "2026-04-02") == (0, ["T1 diagnosed"])
    assert opened("move", "T1", "repaired", "--on", "2026-04-03") == (0, ["T1 repaired"])
    assert opened("move", "T1", "closed", "--on", "2026-04-03") == (0, ["T1 closed, charge 0.00"])


def test_skipping_a_step_refused(opened):
    assert opened("move", "T1", "repaired", "--on", "2026-04-02") == (4, [])


def test_moving_back_refused(opened):
    opened("move", "T1", "diagnosed", "--on", "2026-04-02")
    assert opened("move", "T1", "open", "--on", "2026-04-02") == (4, [])


def test_nothing_moves_after_closed(opened):
    for status in ("diagnosed", "repaired", "closed"):
        opened("move", "T1", status, "--on", "2026-04-02")
    assert opened("move", "T1", "closed", "--on", "2026-04-03") == (4, [])
    assert opened("move", "T1", "open", "--on", "2026-04-03") == (4, [])


def test_unknown_status_refused(opened):
    assert opened("move", "T1", "lost", "--on", "2026-04-02") == (2, [])


def test_unknown_ticket_refused(opened):
    assert opened("move", "T2", "diagnosed", "--on", "2026-04-02") == (2, [])


def test_move_before_previous_move_refused(opened):
    opened("move", "T1", "diagnosed", "--on", "2026-04-05")
    assert opened("move", "T1", "repaired", "--on", "2026-04-04") == (2, [])
    assert opened("move", "T1", "repaired", "--on", "2026-04-05") == (0, ["T1 repaired"])


def test_move_before_opening_refused(opened):
    assert opened("move", "T1", "diagnosed", "--on", "2026-03-31") == (2, [])
