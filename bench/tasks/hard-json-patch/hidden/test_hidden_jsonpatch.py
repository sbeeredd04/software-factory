"""Hidden tests for jsonpatch.apply_patch: RFC 6902 (JSON Patch) over RFC 6901 (JSON Pointer).

No external oracle; cases are the RFC 6902 appendix A examples plus rules stated in the two RFCs.
"""
import copy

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
def jp(no_external_tools):
    return importlib.import_module("jsonpatch")


def ok(jp, doc, patch, expected):
    assert jp.apply_patch(doc, patch) == expected


def fails(jp, doc, patch):
    with pytest.raises(jp.JsonPatchError):
        jp.apply_patch(doc, patch)


# RFC 6902 appendix A
def test_a1_add_object_member(jp):
    ok(jp, {"foo": "bar"}, [{"op": "add", "path": "/baz", "value": "qux"}], {"baz": "qux", "foo": "bar"})


def test_a2_add_array_element(jp):
    ok(jp, {"foo": ["bar", "baz"]}, [{"op": "add", "path": "/foo/1", "value": "qux"}], {"foo": ["bar", "qux", "baz"]})


def test_a3_remove_object_member(jp):
    ok(jp, {"baz": "qux", "foo": "bar"}, [{"op": "remove", "path": "/baz"}], {"foo": "bar"})


def test_a4_remove_array_element(jp):
    ok(jp, {"foo": ["bar", "qux", "baz"]}, [{"op": "remove", "path": "/foo/1"}], {"foo": ["bar", "baz"]})


def test_a5_replace_value(jp):
    ok(jp, {"baz": "qux", "foo": "bar"}, [{"op": "replace", "path": "/baz", "value": "boo"}], {"baz": "boo", "foo": "bar"})


def test_a6_move_value(jp):
    doc = {"foo": {"bar": "baz", "waldo": "fred"}, "qux": {"corge": "grault"}}
    ok(jp, doc, [{"op": "move", "from": "/foo/waldo", "path": "/qux/thud"}],
       {"foo": {"bar": "baz"}, "qux": {"corge": "grault", "thud": "fred"}})


def test_a7_move_array_element(jp):
    ok(jp, {"foo": ["all", "grass", "cows", "eat"]}, [{"op": "move", "from": "/foo/1", "path": "/foo/3"}],
       {"foo": ["all", "cows", "eat", "grass"]})


def test_a8_test_success(jp):
    doc = {"baz": "qux", "foo": ["a", 2, "c"]}
    ok(jp, doc, [{"op": "test", "path": "/baz", "value": "qux"}, {"op": "test", "path": "/foo/1", "value": 2}], doc)


def test_a9_test_failure(jp):
    fails(jp, {"baz": "qux"}, [{"op": "test", "path": "/baz", "value": "bar"}])


def test_a10_add_nested_member(jp):
    ok(jp, {"foo": "bar"}, [{"op": "add", "path": "/child", "value": {"grandchild": {}}}], {"foo": "bar", "child": {"grandchild": {}}})


def test_a11_ignore_unrecognized_members(jp):
    ok(jp, {"foo": "bar"}, [{"op": "add", "path": "/baz", "value": "qux", "xyz": 123}], {"foo": "bar", "baz": "qux"})


def test_a12_add_to_nonexistent_target(jp):
    fails(jp, {"foo": "bar"}, [{"op": "add", "path": "/baz/bat", "value": "qux"}])


def test_a14_escape_ordering(jp):
    doc = {"/": 9, "~1": 10}
    ok(jp, doc, [{"op": "test", "path": "/~01", "value": 10}], doc)


def test_a15_comparing_strings_and_numbers(jp):
    fails(jp, {"/": 9, "~1": 10}, [{"op": "test", "path": "/~01", "value": "10"}])


def test_a16_add_array_value(jp):
    ok(jp, {"foo": ["bar"]}, [{"op": "add", "path": "/foo/-", "value": ["abc", "def"]}], {"foo": ["bar", ["abc", "def"]]})


# JSON Pointer (RFC 6901)
def test_pointer_slash_escape(jp):
    ok(jp, {"a/b": 1}, [{"op": "replace", "path": "/a~1b", "value": 2}], {"a/b": 2})


def test_pointer_tilde_escape(jp):
    ok(jp, {"m~n": 1}, [{"op": "remove", "path": "/m~0n"}], {})


def test_pointer_empty_key(jp):
    ok(jp, {"": 1, "a": 2}, [{"op": "replace", "path": "/", "value": 5}], {"": 5, "a": 2})


def test_pointer_numeric_key_on_object(jp):
    ok(jp, {"0": "zero"}, [{"op": "replace", "path": "/0", "value": "nil"}], {"0": "nil"})


def test_pointer_dash_is_plain_key_on_object(jp):
    ok(jp, {}, [{"op": "add", "path": "/-", "value": 1}], {"-": 1})


def test_pointer_without_leading_slash_fails(jp):
    fails(jp, {"a": 1}, [{"op": "replace", "path": "a", "value": 2}])


def test_pointer_invalid_escape_fails(jp):
    fails(jp, {"a~2b": 1}, [{"op": "remove", "path": "/a~2b"}])


def test_array_index_leading_zero_fails(jp):
    fails(jp, {"a": [1, 2, 3]}, [{"op": "replace", "path": "/a/01", "value": 9}])


def test_array_index_not_a_number_fails(jp):
    fails(jp, {"a": [1, 2]}, [{"op": "remove", "path": "/a/x"}])


def test_pointer_through_scalar_fails(jp):
    fails(jp, {"a": 5}, [{"op": "add", "path": "/a/b", "value": 1}])


# add
def test_add_replaces_existing_member(jp):
    ok(jp, {"a": 1}, [{"op": "add", "path": "/a", "value": 2}], {"a": 2})


def test_add_at_array_end_by_index(jp):
    ok(jp, [1, 2], [{"op": "add", "path": "/2", "value": 3}], [1, 2, 3])


def test_add_past_array_end_fails(jp):
    fails(jp, [1, 2], [{"op": "add", "path": "/3", "value": 3}])


def test_add_root_replaces_document(jp):
    ok(jp, {"a": 1}, [{"op": "add", "path": "", "value": [1, 2]}], [1, 2])


def test_add_null_value(jp):
    ok(jp, {}, [{"op": "add", "path": "/a", "value": None}], {"a": None})


def test_add_without_value_fails(jp):
    fails(jp, {}, [{"op": "add", "path": "/a"}])


# remove / replace
def test_remove_missing_member_fails(jp):
    fails(jp, {"a": 1}, [{"op": "remove", "path": "/b"}])


def test_remove_array_dash_fails(jp):
    fails(jp, [1, 2], [{"op": "remove", "path": "/-"}])


def test_remove_index_out_of_range_fails(jp):
    fails(jp, [1, 2], [{"op": "remove", "path": "/2"}])


def test_replace_missing_member_fails(jp):
    fails(jp, {"a": 1}, [{"op": "replace", "path": "/b", "value": 2}])


def test_replace_root(jp):
    ok(jp, {"a": 1}, [{"op": "replace", "path": "", "value": {"b": 2}}], {"b": 2})


def test_replace_array_element_keeps_length(jp):
    ok(jp, [1, 2, 3], [{"op": "replace", "path": "/1", "value": 9}], [1, 9, 3])


# move / copy
def test_move_into_own_child_fails(jp):
    fails(jp, {"a": {"b": {}}}, [{"op": "move", "from": "/a", "path": "/a/b/c"}])


def test_move_to_same_location_is_noop(jp):
    ok(jp, {"a": [1, 2]}, [{"op": "move", "from": "/a", "path": "/a"}], {"a": [1, 2]})


def test_move_missing_source_fails(jp):
    fails(jp, {"a": 1}, [{"op": "move", "from": "/x", "path": "/y"}])


def test_move_to_sibling_with_shared_prefix_name(jp):
    ok(jp, {"a": 1, "ab": {}}, [{"op": "move", "from": "/a", "path": "/ab/a"}], {"ab": {"a": 1}})


def test_copy_is_independent(jp):
    result = jp.apply_patch({"a": {"x": 1}}, [{"op": "copy", "from": "/a", "path": "/b"},
                                              {"op": "add", "path": "/b/y", "value": 2}])
    assert result == {"a": {"x": 1}, "b": {"x": 1, "y": 2}}


def test_copy_missing_from_member_fails(jp):
    fails(jp, {"a": 1}, [{"op": "copy", "path": "/b"}])


# test op uses JSON equality
def test_test_numbers_int_and_float_equal(jp):
    ok(jp, {"a": 1}, [{"op": "test", "path": "/a", "value": 1.0}], {"a": 1})


def test_test_boolean_is_not_number(jp):
    fails(jp, {"a": 1}, [{"op": "test", "path": "/a", "value": True}])


def test_test_false_is_not_zero(jp):
    fails(jp, {"a": [0]}, [{"op": "test", "path": "/a", "value": [False]}])


def test_test_object_member_order_irrelevant(jp):
    doc = {"a": {"x": 1, "y": [1, {"z": None}]}}
    ok(jp, doc, [{"op": "test", "path": "/a", "value": {"y": [1, {"z": None}], "x": 1}}], doc)


def test_test_array_order_matters(jp):
    fails(jp, {"a": [1, 2]}, [{"op": "test", "path": "/a", "value": [2, 1]}])


def test_test_whole_document(jp):
    ok(jp, [1], [{"op": "test", "path": "", "value": [1]}], [1])


# patch-level behaviour
def test_operations_apply_in_sequence(jp):
    ok(jp, {}, [{"op": "add", "path": "/a", "value": []}, {"op": "add", "path": "/a/-", "value": 1},
                {"op": "add", "path": "/a/0", "value": 0}, {"op": "move", "from": "/a", "path": "/b"}], {"b": [0, 1]})


def test_unknown_op_fails(jp):
    fails(jp, {}, [{"op": "merge", "path": "/a", "value": 1}])


def test_missing_op_fails(jp):
    fails(jp, {}, [{"path": "/a", "value": 1}])


def test_input_document_is_not_mutated(jp):
    doc = {"a": [1, 2], "b": {"c": 1}}
    before = copy.deepcopy(doc)
    jp.apply_patch(doc, [{"op": "add", "path": "/a/-", "value": 3}, {"op": "remove", "path": "/b/c"}])
    assert doc == before


def test_failed_patch_leaves_input_untouched(jp):
    doc = {"a": 1}
    with pytest.raises(jp.JsonPatchError):
        jp.apply_patch(doc, [{"op": "add", "path": "/b", "value": 2}, {"op": "remove", "path": "/zzz"}])
    assert doc == {"a": 1}


def test_value_is_not_aliased_into_result(jp):
    value = {"k": [1]}
    result = jp.apply_patch({}, [{"op": "add", "path": "/v", "value": value}])
    value["k"].append(2)
    assert result == {"v": {"k": [1]}}
