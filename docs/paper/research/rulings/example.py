# run: python3 -B -m pytest -q -p no:cacheprovider tests/test_ruling_evidence.py
# at: tests/test_ruling_evidence.py
import runpy
from pathlib import Path

def test_replacement_and_unrelated_entry():
    mod = Path(__file__).resolve().parents[1]/"plugins/factory/factory_cli/ruling_delta.py"
    assert mod.is_file(), "no reader to connect a portable revision to the latest rulings"
    delta = runpy.run_path(str(mod))["lineage"]
    entries = [
        {"id":"I1","status":"active","supersedes":[]},
        {"id":"I2","status":"active","supersedes":[]},
        {"id":"I3","status":"active","supersedes":["I1"]},
    ]
    assert delta(entries[:2],entries)["replaced"] == {"I1":["I3"]}
    assert delta(entries[:2],entries)["review"] == []
    assert delta(entries[:2],entries+[
        {"id":"I4","status":"active","supersedes":["I1"]},
    ])["review"] == ["I1"]
