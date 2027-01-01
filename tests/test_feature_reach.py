"""Check feature reach and the parallel preview against their separate overlap rules."""

from itertools import combinations, product

import pytest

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


def test_affected_ignores_leading_dot_segments_only_for_file_comparisons(cli, project):
    from test_features import add

    add(cli, project, "source", "--status", "shipped", "--test", "source-check", "--writes", "./totals",
        "--file", "./src/a.py", "--file", "././src/b.py", "--file", "src/c.py")
    add(cli, project, "report", "--status", "verified", "--test", "report-check", "--reads", "./totals")
    add(cli, project, "other", "--status", "shipped", "--test", "other-check", "--reads", "totals")
    for path in ("src/a.py", "src/b.py", "./src/c.py", "././src/c.py"):
        code, result, _ = cli(project, "feature", "affected", "--file", path, "--file", "./src/missing.py")
        assert code == 0 and result["touched"] == ["source"]
        assert result["changed"] == sorted([path, "./src/missing.py"])
        assert result["selected"] == ["report", "source"]
        assert result["reasons"]["source"]["path"] == path
        assert result["reasons"]["report"]["via"] == "source"
        assert result["data"] == ["./totals"]
        assert result["unmatched"] == ["./src/missing.py"]
    code, shown, _ = cli(project, "feature", "show", "source")
    assert code == 0 and shown["feature"]["files"] == ["./src/a.py", "././src/b.py", "src/c.py"]


def test_parallel_matches_file_aliases_but_keeps_data_names_distinct():
    graph = {
        "busy": entry(files=["././src/a.py"], writes=["./totals"], status="in_progress"),
        "same": entry(files=["src/a.py"], status="pending"),
        "other": entry(reads=["totals"], status="pending"),
    }
    result = feature_select.parallel(graph)
    assert result["free"] == result["group"] == ["other"]
    conflict, = result["conflicts"]
    assert (conflict["a"], conflict["b"]) == ("busy", "same")
    assert conflict["files"] == ["././src/a.py", "src/a.py"] and not conflict["data"]


def test_internal_file_aliases_block_shared_edits_and_keep_data_names_literal():
    for alias in ("src/./rates.py", "./src//rates.py", "src//././rates.py", ".//src/rates.py"):
        graph = {
            "busy": entry(files=[alias], writes=["tax/./rates"], status="in_progress"),
            "copy": entry(files=["src/rates.py"], status="pending"),
            "other": entry(files=["src/rates.py.bak"], reads=["tax/rates"], status="pending"),
        }
        preview = feature_select.parallel(graph)
        assert preview["group"] == preview["free"] == ["other"]
        assert preview["conflicts"] == [
            {"a": "busy", "b": "copy", "files": sorted([alias, "src/rates.py"]), "data": []}
        ]
        assert feature_select.select(graph, ["src/rates.py"])["touched"] == ["busy", "copy"]


def test_internal_aliases_leave_patterns_and_non_project_paths_alone():
    for path in ("/src//a", "src/../lib//a", "src/./*.py", "src/[/.//]a", ".// foo", ".//"):
        assert feature_select._file_spellings(path) == (path, path, path)


@pytest.mark.parametrize("pattern, path", [
    ("src/./*.py", "./src/./rates.py"),
    ("./src//*.py", "src//rates.py"),
    ("src/.", "./src/./rates.py"),
])
def test_prefix_only_matches_survive_literal_normalization(pattern, path):
    graph = {"busy": entry(files=[pattern], status="in_progress"),
             "copy": entry(files=[path], status="pending")}
    assert not feature_select.parallel(graph)["free"]
    assert feature_select.select(graph, [path])["touched"] == ["busy", "copy"]


def test_normalized_directory_never_selects_a_regular_file():
    graph = {"owner": entry(files=["src/dir//"])}
    assert not feature_select.select(graph, ["src/dir"])["selected"]
    assert feature_select.select(graph, ["src/dir/file.py"])["selected"] == ["owner"]


def test_directory_ending_in_space_keeps_its_own_files(cli, project):
    from test_features import add

    add(cli, project, "owner", "--file", "src/dir //")
    for folder in ("src/dir ", "src/dir"):
        (project / folder).mkdir(parents=True)
        (project / folder / "file.py").touch()
    code, coverage, _ = cli(project, "feature", "coverage", "--all")
    assert code == 0
    assert coverage["files"]["src/dir /file.py"]["owners"] == ["owner"]
    assert coverage["files"]["src/dir/file.py"]["owners"] == []


def test_file_aliases_keep_literal_paths_and_directory_conflicts():
    graph = {"root": entry(files=["."], status="in_progress"),
             "child": entry(files=["./src/a.py"], status="pending")}
    assert feature_select.parallel(graph)["free"] == []
    assert feature_select.select({"space": entry(files=["./ foo"])}, ["foo"])["unmatched"] == ["foo"]
    assert feature_select.select({"partial": {"reads": [], "writes": []}}, [])["touched"] == []


def test_glob_does_not_consume_a_leading_dot_segment_from_only_one_side():
    graph = {"hidden": entry(files=["./.*"], status="in_progress"),
             "ordinary": entry(files=["./rates.py"], status="pending"),
             "private": entry(files=["./.rates.py"], status="pending")}
    assert feature_select.parallel(graph)["free"] == ["ordinary"]
    for prefix in ("", "./"):
        assert feature_select.select(graph, [prefix + "rates.py"])["touched"] == ["ordinary"]
        assert feature_select.select(graph, [prefix + ".rates.py"])["touched"] == ["hidden", "private"]


def test_an_existing_raw_glob_match_is_retained_even_when_the_key_would_not_match():
    graph = {"hidden": entry(files=["./.*"])}
    assert feature_select.matches("././rates.py", "./.*")
    assert feature_select.select(graph, ["././rates.py"])["touched"] == ["hidden"]


def test_index_agrees_with_pairwise_overlap_for_every_name():
    names = sorted({
        "sum", "summary", "sum/", "sum//", "sum///day", "sum/day", "sum//day", "sum//day/detail",
        "sum//day/", "sum/day/line", "sum/day/line.csv", "sum/day0", "sum/day-1", "sum/夜",
        "/", "//", "/sum", "//sum", "/sum/day", "sum/.", " sum ", "sum/ ", "",
        "sum/*", "sum/?ay", "sum/[df]ay", "sum/[", "*line.csv", "sum*/*", "sum*/day", "*/",
        "sum/?*", "sum/[z-a]ay", "sum/day*", "sum/d?y*", " sum/// ", " sum/* ", "sum/\n", "  ",
    })
    links = feature_select._link_index(names)
    for name in names:
        assert links(name) == [other for other in names if feature_select.overlaps(name, other)]


def test_changed_paths_keep_raw_reasons_and_only_normalize_file_ownership():
    graph = {
        "owner": entry(files=["src/*.py", "./src//a.py", "src/"]),
        "raw": entry(reads=["./src/*.py"]),
        "plain": entry(reads=["src/*.py"]),
        "alias": entry(reads=["src/a.py"]),
        "other": entry(files=["src/dir//"]),
    }
    paths = ["src/z.py", "./src/a.py", "src//b.py", "./src/a.py", "src/dir", "src2/other.py"]
    result = feature_select.select(graph, paths)
    assert result["touched"] == ["owner"]
    assert result["data"] == ["./src/*.py", "src/*.py"]
    assert result["reasons"]["owner"] == {"kind": "file", "path": "./src/a.py"}
    assert result["reasons"]["raw"]["path"] == "./src/a.py"
    assert result["reasons"]["plain"]["path"] == "src//b.py"
    assert result["unmatched"] == ["src2/other.py"]


def test_many_changed_paths_only_check_matching_prefixes(monkeypatch):
    graph = {str(i): entry([f"data/{i:04}/*.csv"], files=[f"src/{i:04}.py"]) for i in range(200)}
    changed = [f"src/{i:04}.py" if i % 2 else f"data/{i:04}/row.csv" for i in range(len(graph))]
    original = feature_select.matches
    calls = 0

    def counted(path, pattern):
        nonlocal calls
        calls += 1
        return original(path, pattern)

    monkeypatch.setattr(feature_select, "matches", counted)
    result = feature_select.select(graph, changed)
    assert result["selected"] == sorted(graph) and not result["unmatched"]
    assert len(result["touched"]) == len(result["data"]) == 100
    assert calls <= 5 * len(graph)


def test_scoped_globs_only_check_names_with_a_matching_prefix(monkeypatch):
    names = sorted(f"package/{i:04}/{leaf}" for i in range(160) for leaf in ("*.py", "app.py"))
    original = feature_select.matches
    calls = 0

    def counted(path, pattern):
        nonlocal calls
        calls += 1
        return original(path, pattern)

    monkeypatch.setattr(feature_select, "matches", counted)
    links = feature_select._link_index(names)
    for i in range(0, len(names), 2):
        for name in names[i:i + 2]:
            assert links(name) == names[i:i + 2]
    assert 0 < calls <= 2 * len(names)


def test_one_glob_does_not_trigger_a_full_scan_for_each_step_in_a_path_chain(monkeypatch):
    size = 400
    graph = {str(i): entry([f"rows/{i}"], [f"rows/{i + 1}"]) for i in range(size)}
    graph["other"] = entry(["unrelated/*"])
    original = feature_select.matches
    calls = 0

    def counted(a, b):
        nonlocal calls
        calls += 1
        return original(a, b)

    monkeypatch.setattr(feature_select, "matches", counted)
    result = feature_select.select(graph, ["rows/0"])
    assert result["selected"] == sorted(str(i) for i in range(size))
    assert 0 < calls <= 2 * (size + 1)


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
    original = feature_select.matches
    calls = 0

    def counted(a, b):
        nonlocal calls
        calls += 1
        return original(a, b)

    monkeypatch.setattr(feature_select, "matches", counted)
    assert feature_select.parallel(graph) == expected
    assert 0 < calls <= 2 * len(graph)


def test_previews_expose_unknowns_without_executing_or_changing_the_plan(cli, project):
    from test_features import add

    add(cli, project, "source", "--file", "src", "--writes", "totals/", "--status", "shipped",
        "--test", "touch ran")
    add(cli, project, "print", "--reads", "totals/day", "--reads", "rates", "--writes", "receipt")
    add(cli, project, "copy", "--reads", "receipt", "--status", "verified", "--test", "touch ran")
    add(cli, project, "busy", "--status", "in_progress")
    add(cli, project, "unknown")
    path = project / ".factory/features.json"
    before = path.read_bytes()
    code, affected, _ = cli(project, "feature", "affected", "--file", "src/app.py", "--file", "other")
    assert code == 0 and affected["selected"] == ["copy", "source"]
    assert affected["unmatched"] == ["other"]
    assert affected["coverage_gaps"] == {
        "empty_map": False, "unmapped": [], "without_tests": ["print"],
        "reads_without_writer": {"print": ["rates"]},
    }

    code, preview, _ = cli(project, "feature", "parallel")
    assert code == 0 and preview["group"] == ["print", "unknown"]
    assert preview["unmapped"] == ["unknown"]
    assert preview["coverage_gaps"] == {
        "empty_map": False, "unmapped": ["busy", "unknown"], "without_tests": ["busy", "print", "unknown"],
        "reads_without_writer": {"print": ["rates"]},
    }
    assert path.read_bytes() == before and not (project / "ran").exists()


def test_empty_map_is_unknown_in_both_previews(cli, project):
    for args in (("affected", "--file", "app.py"), ("parallel",)):
        code, result, _ = cli(project, "feature", *args)
        assert code == 0 and result["coverage_gaps"]["empty_map"] is True
    assert not (project / ".factory/features.json").exists()


def test_gaps_check_writer_globs_and_keep_missing_declarations_unknown():
    graph = {
        "writer": entry(writes=["data/*.csv", "hourly/one.json"]),
        "reader": entry(reads=["data/in.csv", "hourly/", "events", "rates", "events"]),
        "partial": {"status": "in_progress"},
    }
    gaps = feature_select.coverage_gaps(graph, ["reader", "partial"])
    assert gaps["unmapped"] == gaps["without_tests"] == ["partial"]
    assert gaps["reads_without_writer"] == {"reader": ["events", "rates"]}


def test_unresolved_reads_do_not_match_each_other(monkeypatch):
    reads = {f"r{i}": entry(reads=[f"*/file-{i}.json"]) for i in range(100)}
    graph = {**reads, "source": entry(writes=["data/file-0.json"])}
    original = feature_select.matches
    calls = 0

    def counted(path, pattern):
        nonlocal calls
        calls += 1
        return original(path, pattern)

    monkeypatch.setattr(feature_select, "matches", counted)
    assert len(feature_select.coverage_gaps(reads, reads)["reads_without_writer"]) == 100
    assert len(feature_select.coverage_gaps(graph, reads)["reads_without_writer"]) == 99
    assert calls <= 2 * len(reads)
