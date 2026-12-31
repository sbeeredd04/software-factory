"""A file in a required directory's place belongs to the project."""

import pytest

from test_setup import dirs, ok, tree

BEGIN = ("begin", "trees", "--session", "one", "--lane", "fast", "--ask", "Add trees")
OWNER_BYTES = b"project data\x00\xff\n"


@pytest.fixture(params=[(), ("--portable",)], ids=["ordinary", "portable"])
def profile(request):
    return request.param


@pytest.fixture(params=["tickets", "runs", "cache", "intent"])
def target(project, request):
    return project / ".factory" / request.param


@pytest.fixture
def blocked(cli, project, profile, target, tmp_path):
    ok(cli, project, "setup", *profile, "--commit")
    target.rename(tmp_path / "original")
    target.write_bytes(OWNER_BYTES)
    return target.relative_to(project).as_posix()


def test_doctor_and_assignment_report_blocked_directory(cli, project, blocked):
    before = tree(project), dirs(project)
    report = ok(cli, project, "doctor")
    assert report["healthy"] is False
    assert any(f["code"] == "blocked_directory" and f["path"] == blocked and f["repair"] is False
               for f in report["faults"])
    if blocked == ".factory/intent":
        assert not any(f["repair"] and f["path"].startswith(blocked + "/") for f in report["faults"])
    view = ok(cli, project, "assignment")
    assert view["runtime"] == "degraded" and "blocked_directory" in view["faults"]
    assert (tree(project), dirs(project)) == before


def test_repair_leaves_blocked_directory_and_missing_sibling_alone(cli, project, blocked):
    sibling = "cache" if blocked == ".factory/tickets" else "tickets"
    (project / ".factory" / sibling).rmdir()
    before = tree(project), dirs(project)
    result = ok(cli, project, "repair")
    assert result["repaired"] == []
    assert any(f["code"] == "blocked_directory" and f["path"] == blocked for f in result["remaining"])
    assert (tree(project), dirs(project)) == before


def assert_refused(cli, project, target, *args):
    before = tree(project), dirs(project)
    code, data, raw = cli(project, *args)
    assert code == 1 and data and data["error"]["code"] == "blocked_directory", raw
    assert target.read_bytes() == OWNER_BYTES
    assert (tree(project), dirs(project)) == before


def test_begin_refuses_before_writing_a_claim(cli, project, blocked):
    assert_refused(cli, project, project / blocked, *BEGIN)


def test_setup_refuses_before_creating_siblings_or_settings(cli, project, profile, target):
    target.parent.mkdir()
    target.write_bytes(OWNER_BYTES)
    assert_refused(cli, project, target, "setup", *profile)


def test_begin_recreates_missing_empty_directories(cli, project, profile):
    ok(cli, project, "setup", *profile, "--commit")
    empty = [project / ".factory" / name for name in ("tickets", "runs", "cache")]
    for path in empty:
        path.rmdir()
    ok(cli, project, *BEGIN)
    assert all(path.is_dir() for path in empty)


def test_dangling_link_is_occupied(cli, project):
    ok(cli, project, "setup", "--portable", "--commit")
    cache = project / ".factory/cache"
    cache.rmdir()
    cache.symlink_to("absent")
    fault, = ok(cli, project, "doctor")["faults"]
    assert fault["code"] == "blocked_directory" and not fault["repair"]
    assert ok(cli, project, "repair")["remaining"] == [fault]
    assert cache.is_symlink() and not cache.exists()


def test_obstruction_precedes_missing_install_recovery(cli, project):
    ok(cli, project, "setup", "--portable", "--commit")
    state = project / ".factory"
    (state / "installed.json").unlink()
    cache = state / "cache"
    cache.rmdir()
    cache.write_bytes(OWNER_BYTES)
    assert_refused(cli, project, cache, *BEGIN)


def test_obstruction_precedes_missing_ticket_request(cli, project):
    ok(cli, project, "setup", "--portable", "--commit")
    tickets = project / ".factory/tickets"
    tickets.rmdir()
    tickets.write_bytes(OWNER_BYTES)
    assert_refused(cli, project, tickets, "begin", "trees", "--session", "one")
