"""Import a reviewed feature inventory through the same writer as one addition."""

import json
from concurrent.futures import ThreadPoolExecutor

import pytest

from factory_cli import common


def batch(cli, root, rows, *args):
    return cli(root, "feature", "add-many", *args, stdin=json.dumps(rows))[:2]


def test_preview_and_import_match_single_adds(project, cli):
    rows = [{"id": "day", "title": " Day ", "status": "verified", "reads": ["raw", "raw", ""],
             "files": ["app/", " app/ "], "tests": ["touch marker"], "ticket": "D-1", "writes": ["daily"]},
            {"id": "mail", "title": "Mail", "lane": "west", "reads": ["daily"]}]
    path = project / ".factory/features.json"
    assert batch(cli, project, rows, "--preview") == (0, {"preview": True, "ids": ["day", "mail"]})
    assert not path.exists()
    code, data = batch(cli, project, rows)
    assert code == 0 and data["added"] == ["day", "mail"]
    saved = path.read_bytes()
    assert not (project / "marker").exists()
    assert cli(project, "feature", "show", "day")[1]["feature"]["files"] == ["app/"]
    assert cli(project, "feature", "affected", "--file", "app/main.py")[1]["touched"] == ["day"]
    assert batch(cli, project, [{"id": "new", "title": "New"}, *rows])[1]["error"]["code"] == "exists"
    assert path.read_bytes() == saved
    assert not (project / "marker").exists()


@pytest.mark.parametrize("invalid", [None, 1, {}, {"id": "a", "title": "repeated"},
                                     {"id": "b", "title": " "}, {"id": "../b", "title": "outside"},
                                     {"id": "b", "title": "B", "test": "typo"},
                                     {"id": "b", "title": "B", "tests": "command"},
                                     {"id": "b", "title": "B", "tests": [None]},
                                     {"id": "b", "title": "B", "ticket": 5},
                                     {"id": "b", "title": "B", "status": ""},
                                     {"id": "b", "title": "B", "status": "finished"},
                                     {"id": "b", "title": "B", "history": []},
                                     {"id": "b", "title": "B", "lane": "x\x00y"}])
def test_all_or_nothing(project, cli, invalid):
    code, result = batch(cli, project, [{"id": "a", "title": "A"}, invalid])
    assert code == 1 and result["error"]["code"] in {"invalid_feature", "invalid_status", "exists"}
    assert not (project / ".factory/features.json").exists()


def test_bad_input_has_no_side_effects(project, cli):
    for text in ("", "{", "{}", "[]", '{"id":1}', '[{"id":"a","id":"b","title":"B"}]',
                 r'[{"id":"a","title":"\ud800"}]'):
        code, data, _ = cli(project, "feature", "add-many", stdin=text)
        assert code == 1 and data["error"]["code"] == "invalid_feature"
    assert not (project / ".factory/features.json").exists()


@pytest.mark.skipif(common.fcntl is None, reason="requires advisory file locks")
def test_one_writer_wins_the_shared_id(project, cli):
    def write(name):
        return batch(cli, project, [{"id": "shared", "title": name}, {"id": name, "title": name}])
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(write, ("red", "blue")))
    assert sorted(c for c, _ in results) == [0, 1]
    features = cli(project, "feature", "show")[1]["features"]
    assert set(features) == {"shared", features["shared"]["title"]}
