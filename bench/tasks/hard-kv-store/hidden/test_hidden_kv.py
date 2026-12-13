"""Hidden tests for kv.py: commands, nested transactions, and durability across processes.

No external oracle; every expectation follows from the task statement.
"""
import signal

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or Path.cwd()).resolve()

# Loaded into every child interpreter through sitecustomize: the implementation under test may not
# start other programs (no shelling out to a reference tool) and may not import blocked modules.
_CHILD_GUARD = '''
import os, subprocess, sys
def _blocked(*args, **kwargs):
    raise RuntimeError("this task must not start external processes")
subprocess.Popen.__init__ = _blocked
for _name in ("system", "popen", "fork", "forkpty", "posix_spawn", "posix_spawnp", "execl", "execle",
              "execlp", "execlpe", "execv", "execve", "execvp", "execvpe", "spawnl", "spawnle", "spawnlp",
              "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe"):
    if hasattr(os, _name):
        setattr(os, _name, _blocked)
_BLOCKED_MODULES = []
class _BlockImports:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in _BLOCKED_MODULES:
            raise ImportError(name + " may not be used in this task")
        return None
sys.meta_path.insert(0, _BlockImports())
'''


@pytest.fixture(scope="session")
def _guard_dirs(tmp_path_factory):
    guard = tmp_path_factory.mktemp("guard")
    (guard / "sitecustomize.py").write_text(_CHILD_GUARD)
    return guard, tmp_path_factory.mktemp("emptybin")


@pytest.fixture(autouse=True)
def no_external_tools(_guard_dirs, monkeypatch):
    """Child processes get the guard via PYTHONPATH and an empty PATH, so git/node/etc. are unreachable."""
    guard, empty_bin = _guard_dirs
    monkeypatch.setenv("PYTHONPATH", str(guard))
    monkeypatch.setenv("PATH", str(empty_bin))
    monkeypatch.delenv("PYTHONSAFEPATH", raising=False)
    yield


SCRIPT = ROOT / "kv.py"


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "data" / "store.db"
    path.parent.mkdir()

    def run(*lines, env_file=True):
        env = {**os.environ}
        if env_file:
            env["KV_FILE"] = str(path)
        else:
            env.pop("KV_FILE", None)
        proc = subprocess.run([sys.executable, str(SCRIPT)], input="".join(l + "\n" for l in lines),
                              cwd=tmp_path, env=env, capture_output=True, text=True, timeout=60)
        assert proc.returncode == 0, proc.stderr
        return proc.stdout.splitlines()

    def start():
        env = {**os.environ, "KV_FILE": str(path)}
        return subprocess.Popen([sys.executable, str(SCRIPT)], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, cwd=tmp_path, env=env, text=True)

    run.path = path
    run.cwd = tmp_path
    run.start = start
    return run


def _eventually(db, key, expected, seconds=10.0):
    deadline = time.monotonic() + seconds
    seen = None
    while time.monotonic() < deadline:
        try:
            seen = db("GET " + key)
        except AssertionError:
            seen = None
        if seen == [expected]:
            return True
        time.sleep(0.1)
    return False


def _send(proc, *lines):
    proc.stdin.write("".join(l + "\n" for l in lines))
    proc.stdin.flush()


def _kill(proc):
    proc.send_signal(signal.SIGKILL)
    proc.wait(timeout=30)


# --- basic commands ---------------------------------------------------------------------------
def test_set_and_get(db):
    assert db("SET a 10", "GET a") == ["10"]


def test_get_missing_prints_null(db):
    assert db("GET nope") == ["NULL"]


def test_set_overwrites(db):
    assert db("SET a 1", "SET a 2", "GET a") == ["2"]


def test_delete(db):
    assert db("SET a 1", "DELETE a", "GET a") == ["NULL"]


def test_delete_missing_key_is_silent(db):
    assert db("DELETE ghost", "GET ghost") == ["NULL"]


def test_keys_are_case_sensitive(db):
    assert db("SET a 1", "SET A 2", "GET a", "GET A") == ["1", "2"]


def test_only_get_and_count_print(db):
    assert db("SET a 1", "SET b 2", "DELETE a", "GET b", "BEGIN", "SET c 3", "COMMIT", "GET c") == ["2", "3"]


def test_count(db):
    assert db("SET a x", "SET b x", "SET c y", "COUNT x", "COUNT y", "COUNT z") == ["2", "1", "0"]


def test_count_after_overwrite(db):
    assert db("SET a x", "SET b x", "SET b y", "COUNT x", "COUNT y") == ["1", "1"]


def test_count_after_delete(db):
    assert db("SET a x", "SET b x", "DELETE a", "COUNT x") == ["1"]


# --- transactions ----------------------------------------------------------------------------
def test_rollback_without_transaction(db):
    assert db("ROLLBACK") == ["NO TRANSACTION"]


def test_commit_without_transaction(db):
    assert db("COMMIT") == ["NO TRANSACTION"]


def test_get_inside_transaction_sees_change(db):
    assert db("SET a 1", "BEGIN", "SET a 2", "GET a") == ["2"]


def test_rollback_restores_value(db):
    assert db("SET a 1", "BEGIN", "SET a 2", "ROLLBACK", "GET a") == ["1"]


def test_rollback_removes_new_key(db):
    assert db("BEGIN", "SET a 2", "ROLLBACK", "GET a") == ["NULL"]


def test_rollback_after_several_sets_of_same_key(db):
    assert db("SET a 1", "BEGIN", "SET a 2", "SET a 3", "DELETE a", "SET a 4", "ROLLBACK", "GET a") == ["1"]


def test_rollback_restores_deleted_key(db):
    assert db("SET a 1", "BEGIN", "DELETE a", "GET a", "ROLLBACK", "GET a") == ["NULL", "1"]


def test_nested_rollback_only_innermost(db):
    assert db("SET a 1", "BEGIN", "SET a 2", "BEGIN", "SET a 3", "ROLLBACK", "GET a",
              "ROLLBACK", "GET a") == ["2", "1"]


def test_nested_delete_rolled_back_to_outer_value(db):
    assert db("BEGIN", "SET a 5", "BEGIN", "DELETE a", "GET a", "ROLLBACK", "GET a") == ["NULL", "5"]


def test_third_rollback_has_no_transaction(db):
    assert db("BEGIN", "BEGIN", "ROLLBACK", "ROLLBACK", "ROLLBACK") == ["NO TRANSACTION"]


def test_commit_applies_all_levels(db):
    assert db("BEGIN", "SET a 1", "BEGIN", "SET b 2", "COMMIT", "GET a", "GET b", "ROLLBACK") == ["1", "2", "NO TRANSACTION"]


def test_count_sees_uncommitted_changes(db):
    assert db("SET a x", "BEGIN", "SET b x", "DELETE a", "SET c x", "COUNT x", "ROLLBACK", "COUNT x") == ["2", "1"]


def test_count_across_nested_levels(db):
    assert db("SET a x", "BEGIN", "SET b x", "BEGIN", "SET a y", "COUNT x", "COUNT y", "ROLLBACK", "COUNT x") == ["1", "1", "2"]


# --- persistence across processes --------------------------------------------------------------
def test_value_survives_restart(db):
    db("SET a 1", "SET b 2")
    assert db("GET a", "GET b") == ["1", "2"]


def test_delete_survives_restart(db):
    db("SET a 1")
    db("DELETE a")
    assert db("GET a") == ["NULL"]


def test_count_after_restart(db):
    db("SET a x", "SET b x")
    assert db("COUNT x") == ["2"]


def test_committed_transaction_survives_restart(db):
    db("SET a 1", "BEGIN", "SET a 2", "BEGIN", "SET b 3", "COMMIT")
    assert db("GET a", "GET b") == ["2", "3"]


def test_rolled_back_change_not_saved(db):
    db("SET a 1", "BEGIN", "SET a 2", "ROLLBACK")
    assert db("GET a") == ["1"]


def test_open_transaction_discarded_at_end_of_input(db):
    db("SET a 1", "BEGIN", "SET a 2", "SET b 9")
    assert db("GET a", "GET b") == ["1", "NULL"]


def test_open_nested_transactions_discarded(db):
    db("BEGIN", "SET a 1", "BEGIN", "SET b 2")
    assert db("GET a", "GET b") == ["NULL", "NULL"]


def test_changes_before_begin_are_kept_when_transaction_discarded(db):
    db("SET a 1", "BEGIN", "DELETE a")
    assert db("GET a") == ["1"]


def test_end_stops_reading(db):
    assert db("SET a 1", "END", "SET a 2", "GET a") == []
    assert db("GET a") == ["1"]


def test_end_discards_open_transaction(db):
    db("SET a 1", "BEGIN", "SET a 2", "END")
    assert db("GET a") == ["1"]


def test_kv_file_environment_variable(db):
    db("SET a 1")
    assert db.path.is_file()


def test_default_file_is_kv_db_in_cwd(db):
    db("SET a 1", env_file=False)
    assert (db.cwd / "kv.db").is_file()
    assert db("GET a", env_file=False) == ["1"]


def test_unicode_and_punctuation_values(db):
    db("SET k café☕", "SET j {\"x\":[1,2]}")
    assert db("GET k", "GET j") == ["café☕", '{"x":[1,2]}']


def test_many_keys_survive_restart(db):
    db(*[f"SET key{i} v{i % 7}" for i in range(300)])
    assert db("GET key0", "GET key299", "COUNT v3") == ["v0", "v5", "43"]


# --- durability while a session is still running ----------------------------------------------
def test_change_outside_transaction_visible_to_other_process_immediately(db):
    proc = db.start()
    try:
        _send(proc, "SET live 1")
        assert _eventually(db, "live", "1"), "SET outside a transaction was not saved immediately"
    finally:
        _kill(proc)


def test_change_outside_transaction_survives_crash(db):
    proc = db.start()
    try:
        _send(proc, "SET a 1", "DELETE b")
        assert _eventually(db, "a", "1")
    finally:
        _kill(proc)
    assert db("GET a") == ["1"]


def test_uncommitted_change_lost_on_crash(db):
    proc = db.start()
    try:
        _send(proc, "SET a 0")
        assert _eventually(db, "a", "0")
        _send(proc, "BEGIN", "SET a 1", "SET z 1")
        time.sleep(0.5)
        assert db("GET a", "GET z") == ["0", "NULL"]
    finally:
        _kill(proc)
    assert db("GET a", "GET z") == ["0", "NULL"]


def test_commit_visible_to_other_process_before_session_ends(db):
    proc = db.start()
    try:
        _send(proc, "BEGIN", "SET a 1", "BEGIN", "SET b 2", "COMMIT")
        assert _eventually(db, "b", "2"), "COMMIT was not saved immediately"
        assert db("GET a") == ["1"]
    finally:
        _kill(proc)
