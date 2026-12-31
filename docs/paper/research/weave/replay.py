"""Replay product outcomes and compare current feature selection with the saved local runs."""

import csv
from itertools import product
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[3] / "plugins/factory"))
from factory_cli import feature_select


def entry(status, files, reads=(), writes=(), tests=()):
    return dict(status=status, files=files, reads=list(reads), writes=list(writes), tests=list(tests))


def check_selection(source, variant):
    files = {"exact": [source], "alias": ["./" + source], "missing": []}[variant]
    graph = {
        "member": entry("in_progress", files, writes=["quote.total"]),
        "receipt": entry("shipped", ["receipt.py"], ["quote.total"], tests=["python3 -B receipt_check.py"]),
        "dispatch": entry("pending", ["labels.py"], ["carrier.notice"]),
    }
    preview = feature_select.select(graph, [source])
    graph["catalog"] = entry("pending", [source])
    actual = feature_select.select(graph, [source])
    assert not actual["unmatched"]
    assert feature_select.select(graph, ["labels.py"])["selected"] == []
    assert feature_select.coverage_gaps(graph, ["dispatch"])["reads_without_writer"] == {"dispatch": ["carrier.notice"]}
    pending = feature_select.parallel(graph)
    graph["member"]["files"] = [source]
    assert feature_select.select(graph, [source])["selected"] == ["receipt"]
    assert feature_select.parallel(graph)["free"] == ["dispatch"]
    return [bool(preview["unmatched"]), "receipt" in actual["selected"],
            "catalog" in pending["free"], "dispatch" in pending["free"]]


def replay():
    with (ROOT / "records.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    sources = {"shop": "rates.py", "desk": "billing/charge.py"}
    expected = set(product(("original", "prototype", "fixed"), sources, ("exact", "alias", "missing")))
    for row in rows:
        version, name, variant = row["version"], row["product"], row["variant"]
        expected.remove((version, name, variant))
        reaches = variant == "exact" or (version != "original" and variant == "alias")
        fields = ("unmatched_before", "receipt_selected", "catalog_free", "dispatch_free")
        observed = [int(row[key]) for key in fields]
        assert observed == [not reaches, reaches, not reaches, True], row
        assert row["first_verdict"] == ("fail" if reaches else "pass"), row
        assert row["member_ok"] == "1" and row["receipts_ok"] == "0", row
        assert all(row[key] == "1" for key in ("corrected", "final_ok", "owner_recheck")), row
        if version == "fixed":
            assert observed == check_selection(sources[name], variant), row
    assert not expected
    subprocess.run([sys.executable, "-IB", ROOT / "products.py"], check=True)
    print(f"{len(rows)} saved rows checked, 6 current map decisions and 10 product states replayed")


if __name__ == "__main__":
    replay()
