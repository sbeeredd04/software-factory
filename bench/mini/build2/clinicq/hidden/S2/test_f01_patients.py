"""F1: register patients and list them."""
import pytest

pytestmark = pytest.mark.feature("F1")

MON, TUE, WED, THU, SAT = "2026-03-02", "2026-03-03", "2026-03-04", "2026-03-05", "2026-03-07"


def test_register_confirms(cq):
    assert cq("add-patient", "P1", "Ada Moss") == (0, ["registered P1"])


def test_duplicate_id_refused(cq):
    cq("add-patient", "P1", "Ada Moss")
    assert cq("add-patient", "P1", "Someone Else") == (2, [])


@pytest.mark.parametrize("pid,name", [("", "Ada Moss"), ("P1", "   "), ("  ", "Ada Moss")])
def test_blank_fields_refused(cq, pid, name):
    assert cq("add-patient", pid, name) == (2, [])


def test_list_ordered_by_id_as_text(cq):
    for pid, name in [("P2", "Bo Lind"), ("P10", "Di Okoro"), ("P1", "Ada Moss")]:
        cq("add-patient", pid, name)
    assert cq("patients") == (0, ["P1 | Ada Moss | 0.00", "P10 | Di Okoro | 0.00", "P2 | Bo Lind | 0.00"])


def test_empty_list(cq):
    assert cq("patients") == (0, ["no patients"])


def test_kept_between_runs(cq):
    cq("add-patient", "P1", "Ada Moss")
    assert cq.db.exists()
    assert cq("patients") == (0, ["P1 | Ada Moss | 0.00"])


def test_failed_command_leaves_file_alone(cq):
    cq("add-patient", "P1", "Ada Moss")
    before = cq.db.read_bytes()
    assert cq("add-patient", "P1", "Ada Moss")[0] == 2
    assert cq.db.read_bytes() == before


def test_usage_mistake_returns_2(cq):
    assert cq("add-patient", "P1") == (2, [])
