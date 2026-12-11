"""F1: product models."""
import pytest

pytestmark = pytest.mark.feature("F1")


def test_add_model(wl):
    assert wl("add-model", "KX1", "Kettle X1", "--months", "18") == (0, ["model KX1 added"])


def test_months_default_to_twelve(wl):
    wl("add-model", "KX1", "Kettle X1")
    assert wl("models") == (0, ["KX1 | Kettle X1 | 12 months"])


def test_models_listed_by_id(wl):
    wl("add-model", "ZZ9", "Zester", "--months", "1")
    wl("add-model", "AA1", "Air fryer", "--months", "24")
    assert wl("models") == (0, ["AA1 | Air fryer | 24 months", "ZZ9 | Zester | 1 months"])


def test_no_models(wl):
    assert wl("models") == (0, ["no models"])


def test_duplicate_model_refused(wl):
    wl("add-model", "KX1", "Kettle X1")
    assert wl("add-model", "KX1", "Other") == (2, [])
    assert wl("models") == (0, ["KX1 | Kettle X1 | 12 months"])


@pytest.mark.parametrize("months", ["0", "61", "abc", "1.5"])
def test_bad_months_refused(wl, months):
    assert wl("add-model", "KX1", "Kettle X1", "--months", months) == (2, [])


def test_month_limits_accepted(wl):
    assert wl("add-model", "A", "One", "--months", "1")[0] == 0
    assert wl("add-model", "B", "Sixty", "--months", "60")[0] == 0


def test_blank_name_refused(wl):
    assert wl("add-model", "KX1", "  ") == (2, [])


def test_models_kept_in_file_shape(wl):
    wl("add-model", "KX1", "Kettle X1", "--months", "18")
    models = wl.data()["models"]
    assert [{k: m[k] for k in ("model", "name", "months")} for m in models] == [
        {"model": "KX1", "name": "Kettle X1", "months": 18}]
