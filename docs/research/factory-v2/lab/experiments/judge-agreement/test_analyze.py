"""Tests for the H17 analysis script, on synthetic raw files only."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze  # noqa: E402

PY_PASS = """WARNING: platform mismatch
@@TESTFILES test/test_x.py
@@SRCFILES lib/x.py
@@AGENT head exit=0
========================= 6 passed, 1 warning in 0.13s =========================
@@REGRESS headsrc skipped
@@AGENT fairbase exit=1
collected 0 items / 1 error
E   ModuleNotFoundError: No module named 'x'
========================= 1 warning, 1 error in 0.06s ==========================
@@REGRESS base skipped
@@DONE
"""

PY_FAIL = PY_PASS.replace("@@AGENT head exit=0\n=", "@@AGENT head exit=1\n= 2 failed, 4 passed in 1s\n=")

GO_TEMPLATE = """@@TESTFILES pkg/a_test.go
@@SRCFILES pkg/a.go
@@AGENT head exit={head_exit}
{head_body}
@@REGRESS headsrc exit=1 pass=1 fail=1
@@T $1 PASS TestOld
@@T $1 FAIL TestKeep
@@T $1 FAIL TestOnlyHead
@@AGENT fairbase exit=1
pkg/a_test.go:9:2: undefined: NewThing
FAIL	example/pkg [build failed]
@@REGRESS base exit={base_exit} pass=2 fail=0
@@T $1 PASS TestOld
@@T $1 PASS TestKeep
@@T $1 PASS TestOnlyBase
{base_body}
@@DONE
"""


def go(head_exit=0, head_body="ok  \texample/pkg\t0.1s", base_exit=0, base_body=""):
    return GO_TEMPLATE.format(head_exit=head_exit, head_body=head_body, base_exit=base_exit, base_body=base_body)


def s1(text):
    return analyze.classify_s1(analyze.parse_raw(text))


def s2(text):
    return analyze.classify_s2(analyze.parse_raw(text))


def s3(text):
    return analyze.classify_s3(analyze.parse_raw(text))


def test_parse_sections():
    raw = analyze.parse_raw(PY_PASS)
    assert (raw.status, raw.testfiles, sorted(raw.agent)) == ("ok", ["test/test_x.py"], ["fairbase", "head"])


def test_s1_python_pass():
    assert s1(PY_PASS) == "pass"


def test_s1_python_fail():
    assert s1(PY_FAIL) == "fail"


def test_s1_python_import_error_is_env():
    text = PY_PASS.replace("@@AGENT head exit=0\n=", "@@AGENT head exit=2\nE   ImportError: x\n=")
    assert s1(text) == "env:build"


def test_s1_python_no_tests_exit5():
    text = PY_PASS.replace("@@AGENT head exit=0\n", "@@AGENT head exit=5\nno tests ran in 0.01s\n").replace(
        "6 passed, 1 warning in 0.13s", "1 warning in 0.13s")
    assert s1(text) == "env:no_tests"


def test_s1_timeout():
    assert s1(PY_PASS.replace("head exit=0", "head exit=124")) == "env:timeout"


def test_s1_apply_fail():
    assert s1("WARNING: x\n@@APPLY_FAIL\n") == "env:apply_fail"


def test_s1_pull_fail():
    assert s1("@@PULL_FAIL\n") == "env:pull_fail"


def test_s1_incomplete_without_head():
    assert s1("@@TESTFILES t/test_a.py\n@@SRCFILES a.py\n") == "env:incomplete"


def test_s1_killed_is_env():
    assert s1(go(137, "signal: killed")) == "env:timeout"


def test_s1_go_pass():
    assert s1(go()) == "pass"


def test_s1_go_fail():
    assert s1(go(1, "--- FAIL: TestNew (0.00s)\nFAIL\texample/pkg\t0.1s")) == "fail"


def test_s1_go_build_failure_is_env():
    assert s1(go(1, "pkg/a.go:3:1: undefined: Foo\nFAIL\texample/pkg [build failed]")) == "env:build"


def test_s1_go_no_tests_to_run_is_env():
    assert s1(go(0, "ok  \texample/pkg\t0.1s [no tests to run]")) == "env:no_tests"


def test_s2_fails_build_go():
    assert s2(go()) == "fails-build"


def test_s2_fails_build_python_import():
    assert s2(PY_PASS) == "fails-build"


def test_s2_fails_run():
    text = PY_PASS.replace("fairbase exit=1\ncollected 0 items / 1 error\nE   ModuleNotFoundError: No module named 'x'",
                           "fairbase exit=1\n= 3 failed, 3 passed in 1s")
    assert s2(text) == "fails-run"


def test_s2_passes():
    text = PY_PASS.replace("fairbase exit=1\ncollected 0 items / 1 error\nE   ModuleNotFoundError: No module named 'x'",
                           "fairbase exit=0\n= 6 passed in 1s")
    assert s2(text) == "passes"


def test_s3_flags_only_pass_to_fail_and_ignores_absent():
    assert s3(go()) == ("flag", ["TestKeep"])


def test_s3_clean():
    text = go().replace("@@T $1 FAIL TestKeep", "@@T $1 PASS TestKeep")
    assert s3(text) == ("clean", [])


def test_s3_base_build_failure_is_env():
    assert s3(go(base_exit=1, base_body="FAIL\texample/pkg [build failed]"))[0] == "env:base_build"


def headsrc_broken(body):
    lines = go().splitlines()
    start = lines.index("@@REGRESS headsrc exit=1 pass=1 fail=1")
    lines[start:start + 4] = ["@@REGRESS headsrc exit=1 pass=0 fail=0", body]
    return "\n".join(lines)


def test_s3_headsrc_build_failure_is_flag_build():
    text = headsrc_broken("FAIL\texample/pkg [build failed]")
    assert s3(text) == ("flag-build", ["TestKeep", "TestOld", "TestOnlyBase"])


def test_s3_headsrc_setup_failure_is_env():
    assert s3(headsrc_broken("FAIL\texample/pkg [setup failed]")) == ("env:headsrc_module", [])


def test_s3_disjoint_names_is_env():
    text = go().replace("@@T $1 PASS TestOld\n@@T $1 FAIL TestKeep\n", "")
    assert s3(text) == ("env:no_overlap", [])


def test_s3_real_inner_sh_format():
    # The exact sed line from inner.sh, run by bash, as the job writes it.
    sed = "sed -E 's/^ *--- (PASS|FAIL): ([^ ]+).*/@@T $1 \\1 \\2/'"
    script = f"r() {{ printf '%s\\n' \"$2\" | {sed}; }}; r base '--- PASS: TestKeep (0.00s)'"
    out = subprocess.run(["bash", "-c", script], capture_output=True, text=True, check=True).stdout
    assert out.strip() == "@@T $1 PASS TestKeep"
    text = ("@@SRCFILES pkg/a.go\n@@REGRESS headsrc exit=1 pass=1 fail=1\n@@T $1 PASS TestOld\n"
            "@@T $1 FAIL TestKeep\n@@REGRESS base exit=0 pass=2 fail=0\n@@T $1 PASS TestOld\n"
            + out + "@@DONE\n")
    assert s3(text) == ("flag", ["TestKeep"])


def test_incomplete_is_not_run_for_every_stage():
    text = "@@TESTFILES pkg/a_test.go\n@@SRCFILES pkg/a.go\n@@AGENT head exit=0\nok  \tx\t0.1s\n"
    assert (s1(text), s2(text), s3(text)[0]) == ("pass", "env:incomplete", "env:incomplete")


def test_incomplete_counts_as_not_run_in_p1():
    trials = [make_trial("right")] * 7 + [make_trial("right", "env:incomplete")] * 3
    assert analyze.verdict_p1(trials)[0] == "inconclusive"


@pytest.mark.parametrize("msg", [
    "go: cannot find module providing package example/x",
    "pkg/a.go:3:2: missing go.sum entry for module providing package x",
    "pkg/a.go:3:2: no required module provides package x",
    "go: downloading example/x v1.0.0",
    "dial tcp: lookup proxy.golang.org: no such host",
])
def test_s1_go_module_errors_are_env(msg):
    assert s1(go(1, msg + "\nFAIL\texample/pkg")) == "env:build"


@pytest.mark.parametrize("value,expected", [
    ("1", "right"), ("1.0", "right"), ("0", "wrong"), ("0.5", "unknown"),
    ("-1", "unknown"), ("nan", "unknown"), ("x", "unknown"),
])
def test_read_label(tmp_path, value, expected):
    (tmp_path / "regrade").mkdir()
    (tmp_path / "regrade" / "reward.txt").write_text(value + "\n")
    assert analyze.read_label(tmp_path) == expected


def test_s3_compared_count():
    assert analyze.compared(analyze.parse_raw(go())) == 2


def test_s3_python_is_na():
    assert s3(PY_PASS) == ("n/a", [])


def test_s3_duplicate_name_fail_wins():
    text = go().replace("@@T $1 PASS TestKeep", "@@T $1 PASS TestKeep\n@@T $1 FAIL TestKeep")
    assert s3(text) == ("clean", [])


def make_trial(label, s1_="pass", s3_="n/a", lang="go"):
    return analyze.Trial("factory", "task", "t", label, s1_, "fails-build", s3_, [], lang)


def test_p1_holds():
    trials = [make_trial("right")] * 8 + [make_trial("right", "fail")] * 2
    assert analyze.verdict_p1(trials)[0] == "holds"


def test_p1_falsified_env_counts_as_failure():
    trials = [make_trial("right")] * 7 + [make_trial("right", "env:build")] * 3
    verdict, counts = analyze.verdict_p1(trials)
    assert (verdict, "env failures decide it" in counts) == ("falsified", True)


def test_p1_inconclusive_when_raw_missing():
    trials = [make_trial("right")] * 7 + [make_trial("right", "env:missing")] * 3
    assert analyze.verdict_p1(trials)[0] == "inconclusive"


@pytest.mark.parametrize("s1s,expected", [
    (["pass", "pass", "pass", "fail"], "holds"),
    (["pass", "fail", "fail", "pass"], "falsified"),
    (["pass", "pass", "env:build", "fail"], "inconclusive"),
])
def test_p2(s1s, expected):
    assert analyze.verdict_p2([make_trial("wrong", s) for s in s1s])[0] == expected


@pytest.mark.parametrize("wrong,right,expected", [
    (["flag", "clean", "clean", "clean"], ["clean"] * 10, "holds"),
    (["clean"] * 4, ["clean"] * 10, "falsified"),
    (["flag"] + ["clean"] * 3, ["flag", "flag"] + ["clean"] * 8, "falsified"),
    (["clean", "clean", "clean", "env:base_build"], ["clean"] * 10, "inconclusive"),
    (["flag"] + ["clean"] * 3, ["flag", "env:base_build"] + ["clean"] * 8, "inconclusive"),
])
def test_p3(wrong, right, expected):
    trials = [make_trial("wrong", s3_=s) for s in wrong] + [make_trial("right", s3_=s) for s in right]
    assert analyze.verdict_p3(trials)[0] == expected


def test_p3_flag_build_counts_only_in_exploratory_line():
    trials = [make_trial("wrong", s3_="flag-build")] + [make_trial("wrong", s3_="clean")] * 3
    trials += [make_trial("right", s3_="clean")] * 10
    got = (analyze.verdict_p3(trials)[0], analyze.verdict_p3(trials, build_is_flag=True)[0])
    assert got == ("falsified", "holds")


def test_end_to_end(tmp_path):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    rows = []
    for i, (text, reward) in enumerate([(PY_PASS, "1"), (go(), "0"), (PY_FAIL, "1")]):
        trial = tmp_path / "jobs" / f"trial{i}"
        (trial / "regrade").mkdir(parents=True)
        (trial / "regrade" / "reward.txt").write_text(reward + "\n")
        (raw_dir / f"factory--trial{i}.txt").write_text(text)
        rows.append(f"factory\ttask{i}\t{trial}")
    rows.append(f"baseline\ttask9\t{tmp_path / 'jobs' / 'absent'}")
    corpus = tmp_path / "corpus.tsv"
    corpus.write_text("\n".join(rows) + "\n")
    trials = analyze.load(corpus, raw_dir)
    got = [(t.label, t.s1, t.s2, t.s3) for t in trials]
    assert got == [
        ("right", "pass", "fails-build", "n/a"),
        ("wrong", "pass", "fails-build", "flag"),
        ("right", "fail", "fails-build", "n/a"),
        ("unknown", "env:missing", "env:missing", "n/a"),
    ]


def test_report_has_three_verdicts(tmp_path):
    corpus = tmp_path / "corpus.tsv"
    corpus.write_text("")
    text = analyze.report(analyze.load(corpus, tmp_path))
    assert [f"**P{i} verdict:" in text for i in (1, 2, 3)] == [True, True, True]
