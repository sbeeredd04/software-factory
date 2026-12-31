"""A link labels one reader command. It is neither a new command nor a verdict."""
import json

import pytest

from conftest import PLUGIN
from factory_cli import feature_link, features
from factory_cli.common import Context, FactoryError

CHECK = "touch would-have-executed"
LINK = ("feature", "link", "send", "read", "--data", "orders/item")


@pytest.fixture
def context(project):
    ctx = Context(project, PLUGIN)
    features.add(ctx, "send", {"title": "Send", "writes": ["orders/item", "orders/other", "unrelated"],
                               "tests": ["check-writer"], "status": "shipped"})
    features.add(ctx, "read", {"title": "Read", "reads": ["orders/*"], "tests": [CHECK, "check-reader"]})
    return ctx


def test_cli_add_replay_replace_and_remove_preserve_metadata(context, cli):
    path = features.map_path(context)
    doc = json.loads(path.read_text())
    doc["extensions"] = {"note": "keep"}
    entry = doc["features"]["read"]
    entry["labels"] = ["keep"]
    path.write_text(json.dumps(doc))
    code, result, out = cli(context.project, *LINK, "--test", CHECK)
    assert code == 0 and result["changed"] and CHECK not in out
    first = path.read_bytes()
    row = {"writer": "send", "data": "orders/item", "command": CHECK}
    entry["link_checks"] = [row]
    entry["updated"] = "2026-01-01T00:00:00Z"
    assert json.loads(first) == doc
    assert feature_link.declarations(features.load(context)) == [{**row, "reader": "read", "valid": True}]
    assert not cli(context.project, *LINK, "--test", CHECK)[1]["changed"]
    assert path.read_bytes() == first
    assert cli(context.project, *LINK, "--test", "check-reader")[1]["changed"]
    row["command"] = "check-reader"
    assert json.loads(path.read_bytes()) == doc
    assert cli(context.project, *LINK, "--remove")[1]["removed"]
    del entry["link_checks"]
    assert json.loads(path.read_bytes()) == doc
    assert not cli(context.project, *LINK, "--remove")[1]["changed"]
    assert not (context.project / "would-have-executed").exists()


@pytest.mark.parametrize("writer,reader,data,command,reason", [
    ("absent", "read", "orders/item", CHECK, "not_found"),
    ("send", "absent", "orders/item", CHECK, "not_found"),
    ("send", "read", "orders/missing", CHECK, "invalid_feature"),
    ("send", "read", "unrelated", CHECK, "invalid_feature"),
    ("send", "read", "orders/item", "check-writer", "invalid_feature"),
    ("send", "read", "orders/item", CHECK + " ", "invalid_feature"),
])
def test_rejects_missing_endpoints_unmatched_data_and_inexact_commands(context, cli, writer, reader, data, command, reason):
    path = features.map_path(context)
    before = path.read_bytes()
    code, result, _ = cli(context.project, "feature", "link", writer, reader, "--data", data, "--test", command)
    assert code == 1 and result["error"]["code"] == reason
    assert path.read_bytes() == before


@pytest.mark.parametrize("args", [[], ["--test", CHECK, "--remove"], ["--test", CHECK, "--test", "check-reader"],
                                  ["--data", "orders/other", "--test", CHECK]])
def test_exactly_one_change_per_call(context, cli, args):
    code, result, _ = cli(context.project, *LINK, *args)
    assert code and result["error"]["code"] == "usage"
    assert feature_link.declarations(features.load(context)) == []


def test_stale_references_remain_visible_and_individually_removable(context, cli):
    assert cli(context.project, *LINK[:-1], "orders/other", "--test", "check-reader")[0] == 0
    assert cli(context.project, *LINK, "--test", CHECK)[0] == 0
    features.update(context, "read", {"tests": ["check-reader"]})
    links = feature_link.declarations(features.load(context))
    assert [(r["data"], r["valid"]) for r in links] == [("orders/item", False), ("orders/other", True)]
    features.update(context, "read", {"reads": ["other"]})
    assert not any(r["valid"] for r in feature_link.declarations(features.load(context)))
    path = features.map_path(context)
    doc = json.loads(path.read_text())
    del doc["features"]["send"]
    path.write_text(json.dumps(doc))
    assert cli(context.project, *LINK, "--remove")[1]["removed"]
    assert feature_link.declarations(features.load(context)) == [{**links[1], "valid": False}]


def test_malformed_and_duplicate_references_cannot_be_silently_overwritten(context):
    path = features.map_path(context)
    doc = json.loads(path.read_text())
    item = {"writer": "send", "data": "orders/item", "command": CHECK}
    for bad in ({}, ["send"], [dict(item, command=None)], [item, dict(item, command="check-reader")]):
        doc["features"]["read"]["link_checks"] = bad
        path.write_text(json.dumps(doc))
        with pytest.raises(FactoryError) as error:
            features.load(context)
        assert error.value.code == "corrupt_json"


def test_failed_write_and_symlink_leave_the_map_unchanged(context, cli):
    path = features.map_path(context)
    before = path.read_bytes()
    code, result, _ = cli(context.project, *LINK, "--test", CHECK, env={"FACTORY_FAULT": "enospc:features.json"})
    assert code == 1 and result["error"]["code"] == "disk_full"
    assert path.read_bytes() == before
    outside = context.project.parent / "outside"
    path.rename(outside)
    path.symlink_to(outside)
    code, result, _ = cli(context.project, *LINK, "--test", CHECK)
    assert code == 1 and result["error"]["code"] == "invalid_feature"
    assert outside.read_bytes() == before


BATCH = ("feature", "link-many")
FIRST = {"writer": "send", "reader": "read", "data": "orders/item", "command": CHECK}
SECOND = {**FIRST, "data": "orders/other", "command": "check-reader"}


def test_many_cli_preview_apply_replay_and_metadata(context, cli):
    features.add(context, "another", {"title": "Another reader", "reads": ["orders/*"], "tests": [CHECK]})
    path = features.map_path(context)
    doc = json.loads(path.read_bytes())
    doc["extra"] = {"version": 4}
    doc["features"]["read"]["note"] = "keep"
    path.write_text(json.dumps(doc))
    rows = [SECOND, FIRST, {**FIRST, "reader": "another"}]
    before = path.read_bytes()
    for preview in (True, False):
        code, result, output = cli(context.project, *BATCH, *(["--preview"] if preview else []), stdin=json.dumps(rows))
        assert code == 0 and CHECK not in output, result
        assert result == {"preview": preview, "total": 3, "added": 3, "unchanged": 0}
        if preview:
            assert path.read_bytes() == before
    for fid, assignments in [("read", [FIRST, SECOND]), ("another", [FIRST])]:
        entry = doc["features"][fid]
        entry["link_checks"] = [{k: v for k, v in row.items() if k != "reader"} for row in assignments]
        entry["updated"] = "2026-01-01T00:00:00Z"
    assert json.loads(path.read_bytes()) == doc
    prior = path.stat()
    code, result, _ = cli(context.project, *BATCH, stdin=json.dumps(rows))
    assert code == 0 and result == {"preview": False, "total": 3, "added": 0, "unchanged": 3}
    assert path.stat().st_ino == prior.st_ino and path.stat().st_mtime_ns == prior.st_mtime_ns
    assert not (context.project / "would-have-executed").exists()


@pytest.mark.parametrize("payload", [
    "", "null", "{}", "[]", "[", "[{}]", "true",
    json.dumps([FIRST, None]), json.dumps([FIRST, []]),
    json.dumps([FIRST, SECOND, {"writer": "send"}]),
    json.dumps([FIRST, {**SECOND, "command": None}]),
    json.dumps([FIRST, {**SECOND, "command": "  "}]),
    json.dumps([FIRST, {**SECOND, "data": "orders/other\0"}]),
    json.dumps([FIRST, {**SECOND, "reader": "\ud800"}]),
    json.dumps([FIRST, {**SECOND, "valid": True}]),
    json.dumps([FIRST, SECOND, FIRST]),
    json.dumps([FIRST, {**FIRST, "command": SECOND["command"]}]),
    json.dumps([FIRST, SECOND]).replace('"data": "orders/other"', '"data": "orders/item", "data": "orders/other"'),
    json.dumps([FIRST, {**SECOND, "writer": "absent"}]),
    json.dumps([FIRST, {**SECOND, "reader": "absent"}]),
    json.dumps([FIRST, {**SECOND, "data": "orders/missing"}]),
    json.dumps([FIRST, {**SECOND, "data": "unrelated"}]),
    json.dumps([FIRST, {**SECOND, "command": "check-writer"}]),
    json.dumps([FIRST, {**SECOND, "command": "check-reader "}]),
])
def test_many_any_bad_row_preserves_whole_map(context, cli, payload):
    path = features.map_path(context)
    before = path.read_bytes()
    code, result, output = cli(context.project, *BATCH, stdin=payload)
    assert code == 1 and result["error"]["code"] in ("invalid_feature", "not_found")
    assert CHECK not in output and not (context.project / "would-have-executed").exists()
    assert path.read_bytes() == before


@pytest.mark.parametrize("flags", [[], ["--preview"]])
def test_many_rejects_replacement_and_stale_replay(context, cli, flags):
    path = features.map_path(context)
    assert cli(context.project, *LINK, "--test", CHECK)[0] == 0
    before = path.read_bytes()
    conflict = [SECOND, {**FIRST, "command": "check-reader"}]
    code, result, output = cli(context.project, *BATCH, *flags, stdin=json.dumps(conflict))
    assert code == 1 and result["error"]["code"] == "exists" and CHECK not in output
    assert path.read_bytes() == before
    features.update(context, "read", {"tests": ["check-reader"]})
    before = path.read_bytes()
    code, result, output = cli(context.project, *BATCH, *flags, stdin=json.dumps([SECOND, FIRST]))
    assert code == 1 and result["error"]["code"] == "invalid_feature" and CHECK not in output
    assert path.read_bytes() == before


def test_many_one_write_and_mixed_existing_assignments(context, monkeypatch, cli):
    import argparse

    assert cli(context.project, *LINK, "--test", CHECK)[0] == 0
    writes = []
    write = feature_link.write_json

    def observe(path, doc):
        writes.append(path)
        write(path, doc)

    monkeypatch.setattr(feature_link, "write_json", observe)
    monkeypatch.setattr(feature_link, "given", lambda: json.dumps([FIRST, SECOND]))
    for preview in (True, False):
        result = feature_link._many(argparse.Namespace(preview=preview), context)
        assert result == {"preview": preview, "total": 2, "added": 1, "unchanged": 1}
        assert writes == ([] if preview else [features.map_path(context)])
    assert not (context.project / "would-have-executed").exists()


def test_many_failed_write_symlinks_and_competing_edit(context, cli, monkeypatch):
    path = features.map_path(context)
    before = path.read_bytes()
    payload = json.dumps([FIRST, SECOND])
    code, result, _ = cli(context.project, *BATCH, stdin=payload, env={"FACTORY_FAULT": "enospc:features.json"})
    assert code == 1 and result["error"]["code"] == "disk_full"
    assert path.read_bytes() == before
    apply = feature_link._apply

    def manual_edit(*args, **kwargs):
        doc = json.loads(before)
        doc["note"] = "keep concurrent edit"
        path.write_text(json.dumps(doc))
        return apply(*args, **kwargs)

    monkeypatch.setattr(feature_link, "_apply", manual_edit)
    with pytest.raises(FactoryError, match="Feature map changed"):
        feature_link._edit(context, [FIRST, SECOND])
    assert json.loads(path.read_bytes()) == {**json.loads(before), "note": "keep concurrent edit"}
    outside = context.project.parent / "outside"
    path.rename(outside)
    existing = outside.read_bytes()
    path.symlink_to(outside)
    code, result, _ = cli(context.project, *BATCH, stdin=payload)
    assert code == 1 and result["error"]["code"] == "invalid_feature"
    assert outside.read_bytes() == existing


def test_many_lane_rejected_and_preview_uses_no_new_locks(context, cli):
    lane = Context(context.project / "lane", PLUGIN, context.project)
    with pytest.raises(FactoryError, match="checkout owning the map"):
        feature_link._edit(lane, [FIRST])
    for lock in (features._lock_path(context), context.state / "cache" / "principles.lock"):
        lock.unlink(missing_ok=True)
    code, result, _ = cli(context.project, *BATCH, "--preview", stdin=json.dumps([FIRST]))
    assert code == 0 and result["added"] == 1
    assert not features._lock_path(context).exists()
    assert not (context.state / "cache" / "principles.lock").exists()
