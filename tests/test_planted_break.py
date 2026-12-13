"""Tests for the H41 mutator and analysis (experiments/planted-break), on synthetic inputs only.

Run: python3 -m pytest -q -p no:cacheprovider tests/test_planted_break.py
"""
from __future__ import annotations

import sys
from pathlib import Path

LAB = Path(__file__).resolve().parents[1] / "docs/research/factory-v2/lab/experiments/planted-break"
sys.path.insert(0, str(LAB))

import analyze as A  # noqa: E402
import mutate as M  # noqa: E402

GO_PATCH = """diff --git a/pkg/a.go b/pkg/a.go
--- a/pkg/a.go
+++ b/pkg/a.go
@@ -1,3 +1,9 @@
 package pkg
+// a comment == here
+func Ok(x int) bool {
+	if x == 3 {
+		return true
+	}
+	return x > 0 && x < 10
+}
diff --git a/pkg/a_test.go b/pkg/a_test.go
--- /dev/null
+++ b/pkg/a_test.go
@@ -0,0 +1,2 @@
+package pkg
+func TestOk(t *testing.T) { if Ok(1) == false { t.Fail() } }
"""

PY_PATCH = """diff --git a/lib/x.py b/lib/x.py
--- a/lib/x.py
+++ b/lib/x.py
@@ -1,2 +1,6 @@
 import os
+def f(a):
+    if a and "x == y":
+        return a
+    return False
diff --git a/tests/test_x.py b/tests/test_x.py
--- /dev/null
+++ b/tests/test_x.py
@@ -0,0 +1,1 @@
+assert f(1) == 1
"""


def ops(patch: str) -> list[tuple[str, str]]:
    return [(m.op, m.after.strip()) for m in M.candidates(patch)]


def test_go_candidates_skip_tests_comments_and_declarations():
    assert ops(GO_PATCH) == [
        ("relational", "if x != 3 {"), ("negate", "if !(x == 3) {"), ("integer", "if x == 4 {"),
        ("boolean", "return false"),
        ("relational", "return x <= 0 && x < 10"), ("logical", "return x > 0 || x < 10"),
        ("integer", "return x > 1 && x < 10"),
    ]


def test_python_candidates_ignore_operators_inside_strings():
    assert ops(PY_PATCH) == [
        ("logical", 'if a or "x == y":'), ("negate", 'if not (a and "x == y"):'),
        ("return", "return None"), ("boolean", "return True"), ("return", "return None"),
    ]


def test_in_string_honours_escapes():
    line = 'x := "a\\" == b" + c == d'
    assert M.in_string(line, line.index("== b"))
    assert not M.in_string(line, line.rindex("=="))


def test_select_keeps_all_up_to_k_and_spaces_evenly_beyond():
    items = list(range(20))
    assert M.select(items[:6]) == items[:6]
    assert M.select(items) == [0, 4, 8, 11, 15, 19]


def test_render_alters_exactly_one_line():
    m = M.candidates(GO_PATCH)[0]
    out = M.render(GO_PATCH, m)
    diff = [(a, b) for a, b in zip(GO_PATCH.splitlines(), out.splitlines()) if a != b]
    assert diff == [("+\tif x == 3 {", "+\tif x != 3 {")]


def test_main_writes_patches_and_table(tmp_path):
    src = tmp_path / "model.patch"
    src.write_text(GO_PATCH)
    assert M.main(["mutate.py", str(src), str(tmp_path / "out")]) == 0
    table = (tmp_path / "out" / "mutants.tsv").read_text().splitlines()
    assert table[0] == "#candidates\t7"
    assert len(list((tmp_path / "out").glob("m*.patch"))) == 6


RAW = """@@TESTFILES pkg/a_test.go
@@SRCFILES pkg/a.go
@@AGENT head exit=0 secs=3
ok  \texample/pkg\t0.1s
@@AGENT fairbase exit=1 secs=5
pkg/a_test.go:2:2: undefined: Ok
FAIL\texample/pkg [build failed]
@@AGENT mut:m01 exit=1 secs=7
--- FAIL: TestOk (0.00s)
FAIL\texample/pkg\t0.1s
@@AGENT mut:m02 exit=0 secs=9
ok  \texample/pkg\t0.1s
@@AGENT mut:m03 exit=1 secs=11
pkg/a.go:4:2: declared and not used: y
FAIL\texample/pkg [build failed]
@@AGENT mut:m04 exit=200
build failed: mutant patch does not apply
@@AGENT mut:m05 exit=124 secs=700
@@DONE
"""


def test_row_classes_mutants_and_rules():
    r = A.row_from_raw("t", "right", RAW, True)
    assert (r.s1, r.s2) == ("pass", "fails-build")
    assert r.mutants == {"m01": "killed", "m02": "survived", "m03": "invalid", "m04": "invalid", "m05": "env"}
    assert (r.revert, r.strict, r.planted, r.valid) == (True, False, True, 2)


def test_no_kill_means_planted_rejects():
    r = A.row_from_raw("t", "right", RAW.replace("--- FAIL: TestOk (0.00s)\n", "").replace("mut:m01 exit=1", "mut:m01 exit=0"), True)
    assert r.mutants["m01"] == "survived"
    assert not r.planted


def rows(wrong_planted: list[bool], right_lost: int) -> list[A.Row]:
    kill = {"m01": "killed"}
    miss = {"m01": "survived"}
    out = [A.Row(f"w{i}", "wrong", True, "pass", "fails-build", dict(kill if p else miss)) for i, p in enumerate(wrong_planted)]
    out += [A.Row("w-head-fail", "wrong", False, "fail", "fails-build")]
    out += [A.Row(f"r{i}", "right", True, "pass", "fails-build", dict(miss if i < right_lost else kill)) for i in range(20)]
    return out


def test_h41_holds_when_a_wrong_patch_is_rejected_and_few_right_lost():
    assert A.verdicts(rows([False, True], 3))["H41"] == "holds"


def test_h41_falsified_when_no_wrong_patch_is_rejected():
    v = A.verdicts(rows([True, True], 0))
    assert (v["H41"], v["P1"], v["P3"]) == ("falsified", "holds", "holds")


def test_h41_falsified_when_too_many_right_lost():
    assert A.verdicts(rows([False, True], 4))["H41"] == "falsified"


def test_h41_inconclusive_when_a_wrong_head_pass_has_no_valid_mutant():
    rs = rows([True, True], 0)
    rs[0].mutants = {"m01": "invalid"}
    assert A.verdicts(rs)["H41"] == "inconclusive"
