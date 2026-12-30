"""Check feature reach and the parallel preview against their separate overlap rules."""

from itertools import combinations, product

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


def pairwise_preview(graph):
    """Independent all-pairs reference for the conflict rows and the greedy group."""
    busy = sorted(f for f in graph if graph[f]["status"] == "in_progress")
    pending = sorted(f for f in graph if graph[f]["status"] == "pending")
    conflicts, edges = [], set()
    for a, b in combinations(busy + pending, 2):
        left, right = graph[a], graph[b]
        files = {name for x, y in product(left["files"], right["files"])
                 if feature_select.overlaps(x, y) for name in (x, y)}
        data = {x for x, y in product(left["reads"] + left["writes"], right["reads"] + right["writes"])
                if feature_select.overlaps(x, y)}
        if files or data:
            conflicts.append(dict(a=a, b=b, files=sorted(files), data=sorted(data)))
            edges.add((a, b))
    free = [f for f in pending if all((b, f) not in edges for b in busy)]
    group = []
    for f in free:
        if all((g, f) not in edges for g in group):
            group.append(f)
    unmapped = [f for f in pending if not any(graph[f][key] for key in ("files", "reads", "writes"))]
    return dict(pending=pending, busy=busy, conflicts=conflicts, free=free, group=group, unmapped=unmapped)


def test_parallel_preserves_pair_order_and_original_declarations():
    graph = {
        "z": entry(["db/"], ["db/", " src "], ["src//", "src//", " "], status="in_progress"),
        "y": entry(["db/夜"], [], ["src/*.py", "*/a"], status="in_progress"),
        "a": entry(["db/?"], ["db/n", "src"], ["src/a.py", "src//a", ""], status="pending"),
        "b": entry(["src/a.py"], [], ["src/[ba].py", "src/["], status="pending"),
        "c": entry(["db"], [], ["src/*.js"], status="pending"),
        "d": entry([], [], ["src"], status="pending"),
        "e": entry([], [], ["*a.py"], status="pending"),
        "free": entry([], [], ["db"], status="pending"),
        "unmapped": entry(status="pending"),
        "ignore": entry(["*"], ["*"], ["*"]),
    }
    for case in ({}, {"unmapped": graph["unmapped"]}, graph, dict(reversed(graph.items()))):
        assert feature_select.parallel(case) == pairwise_preview(case)


def test_parallel_skips_unused_fields_in_a_partial_map():
    graph = {"a": entry(files=["src"], status="pending"),
             "b": {"files": ["src/b.py"], "status": "pending"}}
    expected = pairwise_preview({**graph, "b": entry(files=["src/b.py"], status="pending")})
    assert feature_select.parallel(graph) == expected


def test_parallel_large_sparse_map_avoids_all_pairs(monkeypatch):
    graph = {str(i): entry([f"data/{i}"], [f"data/{i + 1}"], [f"src/{i}.py"],
                           status="in_progress" if i % 15 == 0 else "pending") for i in range(204)}
    graph["extra"] = entry(files=["src/*7.py"], status="pending")
    expected = pairwise_preview(graph)
    original = feature_select.overlaps
    calls = 0

    def counted(a, b):
        nonlocal calls
        calls += 1
        return original(a, b)

    monkeypatch.setattr(feature_select, "overlaps", counted)
    assert feature_select.parallel(graph) == expected
    assert calls <= 2 * len(graph)
