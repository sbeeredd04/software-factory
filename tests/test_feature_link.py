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
