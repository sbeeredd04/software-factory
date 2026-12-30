"""Selection follows data through readers. It never treats a co-writer as a reader."""

from factory_cli import feature_select


def entry(reads=(), writes=(), files=(), *, status="shipped", tests=("check",)):
    return dict(reads=list(reads), writes=list(writes), files=list(files), status=status, tests=list(tests))


def test_diamond_and_cycle_include_the_last_reader_once_even_after_a_skip():
    graph = {
        "invoice": entry(["totals"], ["lines"], status="pending"),
        "receipt": entry(["totals"], ["lines"], tests=()),
        "export": entry(["lines"], ["file"], status="regressed", tests=("a", "b")),
        "reconcile": entry(["file"], ["totals"]),
        "prices": entry(writes=["totals"], files=["price.py"]),
        "elsewhere": entry(["other"]),
    }
    result = feature_select.select(graph, ["price.py", "missing.py", "price.py"])
    assert result["selected"] == ["export", "prices", "reconcile"]
    assert [skip["feature"] for skip in result["skipped"]] == ["invoice", "receipt"]
    assert [row["command"] for row in result["tests"]] == ["a", "b", "check", "check"]
    assert result["touched"] == ["prices"] and result["data"] == ["totals"]
    assert result["unmatched"] == ["missing.py"]
    assert result["reasons"]["export"]["via"] == "invoice"
    assert result["reasons"]["reconcile"]["via"] == "export"
    assert result == feature_select.select(dict(reversed(graph.items())), ["missing.py", "price.py"])


def test_cowriter_only_does_not_expand_but_a_later_input_does():
    graph = {
        "source": entry(files=["app"], writes=["events"]),
        "also": entry(writes=["events", "private"]),
        "bridge": entry(["events"], ["derived"]),
        "writer": entry(["derived"], ["events", "stats"]),
        "report": entry(["stats"]),
        "unrelated": entry(["private"]),
    }
    result = feature_select.select(graph, ["app/record.py"])
    assert result["selected"] == ["also", "bridge", "report", "source", "writer"]
    assert result["reasons"]["writer"]["via"] == "bridge"
    assert result["reasons"]["report"]["via"] == "writer"
    assert result["reasons"]["also"]["kind"] == "co_write"


def test_data_paths_respect_existing_match_rules_and_show_the_start_of_the_chain():
    graph = {
        "ingest": entry(["inbox/*.csv"], ["cache/"]),
        "sum": entry(["cache/day.json"], ["out/result.csv"]),
        "report": entry(["out/*.csv"]),
        "sibling": entry(["cache2/day.json"]),
    }
    result = feature_select.select(graph, ["inbox/one.csv", "outlier"])
    assert result["touched"] == [] and result["data"] == ["inbox/*.csv"]
    assert result["selected"] == ["ingest", "report", "sum"]
    assert result["unmatched"] == ["outlier"]
    assert result["reasons"]["ingest"]["path"] == "inbox/one.csv"
    assert result["reasons"]["sum"]["via"] == "ingest"
    assert result["reasons"]["report"]["via"] == "sum"


def test_no_map_has_no_tests_and_explains_unmatched_files():
    result = feature_select.select({}, ["z", "a"])
    assert result["tests"] == [] and result["reasons"] == {}
    assert result["unmatched"] == ["a", "z"]


def test_index_agrees_with_pairwise_overlap_for_every_name():
    names = sorted({
        "sum", "summary", "sum/", "sum//", "sum///day", "sum/day", "sum//day", "sum//day/detail",
        "sum//day/", "sum/day/line", "sum/day/line.csv", "sum/day0", "sum/day-1", "sum/夜",
        "/", "//", "/sum", "//sum", "/sum/day", "sum/.", " sum ", "sum/ ", "",
        "sum/*", "sum/?ay", "sum/[df]ay", "sum/[", "*line.csv", "sum*/*", "sum*/day", "*/",
    })
    links = feature_select._link_index(names)
    for name in names:
        assert links(name) == [other for other in names if feature_select.overlaps(name, other)]


def test_one_glob_does_not_trigger_a_full_scan_for_each_step_in_a_path_chain(monkeypatch):
    size = 400
    graph = {str(i): entry([f"rows/{i}"], [f"rows/{i + 1}"]) for i in range(size)}
    graph["other"] = entry(["unrelated/*"])
    original = feature_select.overlaps
    calls = 0

    def counted(a, b):
        nonlocal calls
        calls += 1
        return original(a, b)

    monkeypatch.setattr(feature_select, "overlaps", counted)
    result = feature_select.select(graph, ["rows/0"])
    assert result["selected"] == sorted(str(i) for i in range(size))
    assert calls <= 2 * (size + 1)
