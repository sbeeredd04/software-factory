"""Release discovery stays offline by default. Every HTTP response here is invented."""

from __future__ import annotations

import importlib.util
import json
from unittest.mock import Mock

import pytest

from conftest import REPO


@pytest.fixture
def watch(monkeypatch):
    spec = importlib.util.spec_from_file_location("watch", REPO / "scripts" / "watch.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    offline = Mock(side_effect=AssertionError("unexpected network access"))
    monkeypatch.setattr(module.http.client, "HTTPSConnection", offline)
    return module


def entry(tag="v99.0.0", date="2099-01-01T00:00:00Z", **kw):
    return {"tag_name": tag, "published_at": date, "draft": False, "prerelease": False, **kw}


def invoke(watch, capsys, args, expected_code):
    assert watch.main(args) == expected_code
    output = capsys.readouterr()
    assert not output.err
    return json.loads(output.out)


def test_offline_and_unrecognised_options_never_fetch(watch, capsys):
    result = invoke(watch, capsys, [], 0)
    assert result["status"] == "offline" and not result["refresh"]
    assert result["guide"] == "docs/watch/README.md"
    assert set(result["sources"]) == {"anthropics/claude-code", "openai/codex"}
    assert "usage" in invoke(watch, capsys, ["--ref"], 2)
    assert "usage" in invoke(watch, capsys, ["--refresh", "untrusted"], 2)


def test_refresh_gets_only_public_metadata_and_drops_untrusted_prose(watch, capsys, monkeypatch):
    responses = []
    marker = "remote-text-MUST-NOT-APPEAR"
    monkeypatch.setenv("GITHUB_TOKEN", marker)
    for checkpoint in watch.CHECKPOINTS.values():
        rows = [
            entry("alpha", prerelease=True), entry("unpublished", draft=True),
            entry("older", "2000-01-01T00:00:00Z"), entry(*checkpoint),
            entry(name="New hooks and skills", body=f"Review context. $(echo {marker})",
                  html_url="https://example.invalid/unsafe"),
        ]
        response = Mock(status=200)
        response.read.return_value = json.dumps(rows).encode()
        responses.append(response)
    connection = Mock()
    connection.getresponse.side_effect = responses
    constructor = Mock(return_value=connection)
    monkeypatch.setattr(watch.http.client, "HTTPSConnection", constructor)
    result = invoke(watch, capsys, ["--refresh"], 0)
    assert result["status"] == "checked" and marker not in json.dumps(result)
    assert constructor.call_count == connection.close.call_count == 2
    for call in constructor.call_args_list:
        assert call.args == ("api.github.com",) and call.kwargs["timeout"] > 0
    assert connection.request.call_count == 2
    for call, repo, response in zip(connection.request.call_args_list, watch.CHECKPOINTS, responses, strict=True):
        assert call.args == ("GET", f"/repos/{repo}/releases?per_page={watch.PAGE_SIZE}&page=1")
        assert set(call.kwargs["headers"]) == {"Accept", "User-Agent"}
        assert marker not in str(call)
        response.read.assert_called_once_with(watch.BYTE_LIMIT + 1)
        source = result["sources"][repo]
        assert source["checkpoint_found"] and not source["partial"]
        latest, = source["releases"]
        assert latest["categories"] == ["hooks", "skills", "review", "context"]
        assert latest["url"] == f"https://github.com/{repo}/releases/tag/v99.0.0"


def test_checkpoint_beyond_first_page_and_dates_out_of_order(watch):
    repo, checkpoint = next(iter(watch.CHECKPOINTS.items()))
    watch.PAGE_SIZE = 2
    watch.fetch = Mock(side_effect=[[entry("a"), entry("b", prerelease=True)],
                                    [entry(*checkpoint), entry("c", "2099-02-01T00:00:00Z")]])
    result = watch.scan(repo)
    assert result["pages"] == 2 and result["checkpoint_found"] and not result["partial"]
    assert [r["tag"] for r in result["releases"]] == ["c", "a"]


def test_missing_checkpoint_or_rate_limit_keeps_partial_findings(watch, capsys):
    watch.PAGE_SIZE = 1
    watch.PAGE_LIMIT = 2
    watch.fetch = Mock(side_effect=[[entry("a")], [entry("b")], [entry("c")], TimeoutError("secret")])
    result = invoke(watch, capsys, ["--refresh"], 1)
    assert result["status"] == "partial" and "secret" not in json.dumps(result)
    first, second = [result["sources"][repo] for repo in watch.CHECKPOINTS]
    assert first["issue"] == "checkpoint_not_found" and len(first["releases"]) == 2
    assert second["issue"] == "request_failed" and len(second["releases"]) == 1


@pytest.mark.parametrize("status, payload, issue", [
    (302, b"", "request_failed"), (403, b"", "request_failed"), (500, b"", "request_failed"),
    (200, b"not json", "invalid_response"), (200, b"{}", "invalid_response"),
    (200, b"\xff", "invalid_response"), (200, b"[]", "checkpoint_not_found"),
    (200, b"[null]", "invalid_release"), (200, b"[{}]", "invalid_release"),
])
def test_failed_or_malformed_response_is_never_a_clean_check(watch, status, payload, issue):
    connection = Mock()
    response = connection.getresponse.return_value
    response.status = status
    response.read.return_value = payload
    watch.http.client.HTTPSConnection.side_effect = [connection]
    result = watch.scan(next(iter(watch.CHECKPOINTS)))
    assert result["issue"] == issue and result["partial"] and not result["checkpoint_found"]
    connection.close.assert_called_once()


@pytest.mark.parametrize("invalid", [
    entry("../unsafe"), entry(date="2099-02-31T00:00:00Z"), entry(prerelease="false"), entry(body=["unsafe"]),
])
def test_malformed_row_keeps_the_warning_even_if_the_checkpoint_is_present(watch, invalid):
    repo, checkpoint = next(iter(watch.CHECKPOINTS.items()))
    watch.fetch = Mock(return_value=[invalid, entry(*checkpoint)])
    result = watch.scan(repo)
    assert result["checkpoint_found"] and result["partial"] and result["issue"] == "invalid_release"
    assert not result["releases"]
