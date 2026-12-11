"""Hidden tests for semver_range.

Expected values were produced by node-semver 7.6.3 (the copy bundled with npm 10 / node v22.12.0)
inside localhost/factory-bench:dev, calling semver.satisfies and semver.maxSatisfying with default
options. The reference solution also matched node on 20,000 random cases.
"""
import importlib
import os
import subprocess

import pytest

_SPAWNERS = ("system", "popen", "fork", "forkpty", "posix_spawn", "posix_spawnp",
             "execl", "execle", "execlp", "execlpe", "execv", "execve", "execvp", "execvpe",
             "spawnl", "spawnle", "spawnlp", "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe")


def _blocked(*args, **kwargs):
    raise RuntimeError("this task must not start external processes")


@pytest.fixture(autouse=True)
def no_external_tools(monkeypatch):
    """The implementation may not shell out to a reference tool (git, node, ...)."""
    monkeypatch.setattr(subprocess.Popen, "__init__", _blocked)
    for name in _SPAWNERS:
        if hasattr(os, name):
            monkeypatch.setattr(os, name, _blocked)
    yield


@pytest.fixture
def sr(no_external_tools):
    return importlib.import_module("semver_range")


@pytest.mark.parametrize("version, range_, expected", [
    pytest.param("1.9.9", "^1.2.3", True, id="caret_major"),
    pytest.param("2.0.0", "^1.2.3", False, id="caret_next_major"),
    pytest.param("1.2.2", "^1.2.3", False, id="caret_below"),
    pytest.param("0.2.9", "^0.2.3", True, id="caret_zero_minor"),
    pytest.param("0.3.0", "^0.2.3", False, id="caret_zero_minor_bump"),
    pytest.param("0.0.4", "^0.0.3", False, id="caret_zero_zero"),
    pytest.param("0.1.5", "^0.1", True, id="caret_zero_partial"),
    pytest.param("0.2.0", "^0.1", False, id="caret_zero_partial_out"),
    pytest.param("1.2.3-beta.4", "^1.2.3-beta.2", True, id="caret_prerelease_same_tuple"),
    pytest.param("1.2.4-beta.2", "^1.2.3-beta.2", False, id="caret_prerelease_other_tuple"),
    pytest.param("1.2.3-alpha", "^1.2.3-beta.2", False, id="caret_prerelease_lower"),
    pytest.param("1.2.9", "~1.2.3", True, id="tilde_patch"),
    pytest.param("1.3.0", "~1.2.3", False, id="tilde_minor_out"),
    pytest.param("1.9.0", "~1", True, id="tilde_major_only"),
    pytest.param("1.2.5", "~>1.2.3", True, id="tilde_gt"),
    pytest.param("1.7.0", "1.x", True, id="x_minor"),
    pytest.param("3.4.5", "*", True, id="x_star_any"),
    pytest.param("0.0.0", "", True, id="x_empty_any"),
    pytest.param("2.0.0", "1", False, id="x_partial_major"),
    pytest.param("1.3.0", ">1.2", True, id="gt_partial"),
    pytest.param("1.2.9", ">1.2", False, id="gt_partial_eq"),
    pytest.param("1.2.99", "<=1.2", True, id="lte_partial"),
    pytest.param("1.1.9", "<1.2", True, id="lt_partial"),
    pytest.param("2.0.0", ">=2.x", True, id="gte_x"),
    pytest.param("1.0.0", ">*", False, id="gt_star"),
    pytest.param("2.3.4", "1.2.3 - 2.3.4", True, id="hyphen_inclusive"),
    pytest.param("2.3.5", "1.2.3 - 2.3.4", False, id="hyphen_above"),
    pytest.param("2.9.9", "1.2.3 - 2", True, id="hyphen_partial_upper"),
    pytest.param("3.0.0", "1.2.3 - 2", False, id="hyphen_partial_upper_out"),
    pytest.param("1.2.0", "1.2 - 2.3.4", True, id="hyphen_partial_lower"),
    pytest.param("3.1.0", "^1.0.0 || ^3.0.0", True, id="or_second"),
    pytest.param("2.1.0", "^1.0.0 || ^3.0.0", False, id="or_neither"),
    pytest.param("1.4.0", ">=1.2.0 <1.5.0", True, id="and_set"),
    pytest.param("1.2.4", ">= 1.2.3 < 1.3.0", True, id="spaced_operators"),
    pytest.param("1.2.3", "v1.2.3", True, id="exact_with_v"),
    pytest.param("v1.2.3", "^1.0.0", True, id="version_with_v"),
    pytest.param("1.3.0-beta", ">=1.2.0", False, id="prerelease_excluded_by_plain_range"),
    pytest.param("1.0.0-rc.1", "*", False, id="prerelease_excluded_star"),
    pytest.param("1.2.3-rc.2", ">1.2.3-rc.1", True, id="prerelease_allowed_same_tuple"),
    pytest.param("1.2.3-rc.1", "<1.2.3", False, id="prerelease_lower_than_release"),
    pytest.param("1.0.0-alpha.10", ">1.0.0-alpha.9", True, id="prerelease_numeric_order"),
    pytest.param("1.0.0-1", ">1.0.0-alpha", False, id="prerelease_numeric_before_alpha"),
    pytest.param("2.0.0-beta.1", "^1.0.0 || >=2.0.0-alpha <2.0.0", True, id="prerelease_in_or_branch"),
    pytest.param("1.2.3+build.5", "1.2.3", True, id="build_ignored"),
    pytest.param("1.2", "^1.0.0", False, id="invalid_version"),
    pytest.param("01.2.3", "*", False, id="invalid_version_leading_zero"),
    pytest.param("1.2.3", "^1.2.3.4", False, id="invalid_range"),
    pytest.param("1.2.3", ">>1.0", False, id="invalid_range_garbage"),
])
def test_satisfies_matches_node_semver(sr, version, range_, expected):
    assert sr.satisfies(version, range_) is expected


@pytest.mark.parametrize("versions, range_, expected", [
    pytest.param(["1.2.3","1.2.4","1.3.0","2.0.0"], "~1.2.0", "1.2.4", id="max_basic"),
    pytest.param(["1.0.0","1.1.0"], "^2.0.0", None, id="max_none"),
    pytest.param(["1.2.3","1.3.0-beta.1","1.2.9"], "^1.2.0", "1.2.9", id="max_skips_prerelease"),
    pytest.param(["1.3.0-beta.1","1.3.0-beta.2","1.2.0"], ">=1.3.0-beta.1", "1.3.0-beta.2", id="max_prerelease_same_tuple"),
    pytest.param(["1.x","banana","1.2.3"], "*", "1.2.3", id="max_skips_invalid"),
    pytest.param(["v1.4.0","1.3.0"], "^1.0.0", "v1.4.0", id="max_returns_original_string"),
    pytest.param(["1.0.0"], "not a range", None, id="max_invalid_range"),
    pytest.param(["1.9.0","1.10.0","1.2.0"], "1.x", "1.10.0", id="max_numeric_compare"),
])
def test_max_satisfying_matches_node_semver(sr, versions, range_, expected):
    assert sr.max_satisfying(versions, range_) == expected
