"""F9: saving and loading."""
import pytest

pytestmark = pytest.mark.feature("F9")


def test_round_trip_products_and_stock(stocked, tmp_path):
    from stockroom import Inventory

    stocked.receive("BOLT-10", 40)
    stocked.receive("BOLT-10", 7, "ANNEX")
    path = tmp_path / "inv.json"
    stocked.save(path)
    loaded = Inventory.load(path)
    assert loaded.products() == ["BOLT-10", "LAMP-3", "NUT-10"]
    assert loaded.product("LAMP-3") == {"sku": "LAMP-3", "name": "Desk lamp", "unit_price_cents": 1999}
    assert loaded.on_hand("BOLT-10", "ANNEX") == 7
    assert loaded.on_hand("BOLT-10") == 47


def test_loaded_copy_is_independent(stocked, tmp_path):
    from stockroom import Inventory

    path = tmp_path / "inv.json"
    stocked.save(path)
    loaded = Inventory.load(path)
    loaded.receive("BOLT-10", 3)
    assert stocked.on_hand("BOLT-10") == 0
    assert Inventory.load(path).on_hand("BOLT-10") == 0


def test_missing_file(tmp_path):
    from stockroom import Inventory

    with pytest.raises(FileNotFoundError):
        Inventory.load(tmp_path / "nope.json")


@pytest.mark.parametrize("content", ["not json at all", "[1, 2, 3]", '{"hello": "world"}'])
def test_not_a_saved_inventory(tmp_path, content):
    from stockroom import Inventory

    path = tmp_path / "bad.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        Inventory.load(path)
