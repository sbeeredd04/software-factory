import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or Path.cwd()).resolve()
SCRIPT = ROOT / "todo.py"


@pytest.fixture
def todo(tmp_path):
    env = {**os.environ, "TODO_FILE": str(tmp_path / "tasks.json")}

    def run(*args, check_ok=True):
        proc = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=tmp_path, env=env,
                              capture_output=True, text=True, timeout=30)
        if check_ok:
            assert proc.returncode == 0, proc.stderr
        return proc

    run.path = tmp_path / "tasks.json"
    return run


def _list(todo):
    return todo("list").stdout.splitlines()


def test_add_prints_numeric_id(todo):
    assert todo("add", "buy", "milk").stdout.strip().isdigit()


def test_add_then_list(todo):
    task_id = todo("add", "buy", "milk").stdout.strip()
    assert _list(todo) == [f"{task_id} [ ] buy milk"]


def test_list_keeps_creation_order(todo):
    a = todo("add", "first").stdout.strip()
    b = todo("add", "second").stdout.strip()
    assert _list(todo) == [f"{a} [ ] first", f"{b} [ ] second"]


def test_done_marks_task(todo):
    a = todo("add", "first").stdout.strip()
    b = todo("add", "second").stdout.strip()
    todo("done", b)
    assert _list(todo) == [f"{a} [ ] first", f"{b} [x] second"]


def test_remove_deletes_task(todo):
    a = todo("add", "first").stdout.strip()
    b = todo("add", "second").stdout.strip()
    todo("remove", a)
    assert _list(todo) == [f"{b} [ ] second"]


def test_list_with_no_file_is_empty(todo):
    proc = todo("list")
    assert proc.stdout.strip() == ""


def test_saves_valid_json_to_todo_file(todo):
    todo("add", "persist me")
    json.loads(todo.path.read_text())


def test_default_file_is_todo_json_in_cwd(tmp_path):
    env = {k: v for k, v in os.environ.items() if k != "TODO_FILE"}
    subprocess.run([sys.executable, str(SCRIPT), "add", "x"], cwd=tmp_path, env=env,
                   capture_output=True, text=True, timeout=30, check=True)
    assert (tmp_path / "todo.json").is_file()


def test_ids_stay_unique_after_remove(todo):
    ids = [todo("add", name).stdout.strip() for name in ("a", "b", "c")]
    todo("remove", ids[0])
    new = todo("add", "d").stdout.strip()
    assert new not in ids[1:]


def test_new_task_after_remove_is_addressable(todo):
    ids = [todo("add", name).stdout.strip() for name in ("a", "b", "c")]
    todo("remove", ids[0])
    new = todo("add", "d").stdout.strip()
    todo("done", new)
    assert _list(todo) == [f"{ids[1]} [ ] b", f"{ids[2]} [ ] c", f"{new} [x] d"]


def test_unicode_text_round_trips(todo):
    task_id = todo("add", "café ☕").stdout.strip()
    assert _list(todo) == [f"{task_id} [ ] café ☕"]


def test_done_unknown_id_fails(todo):
    todo("add", "a")
    assert todo("done", "999", check_ok=False).returncode != 0


def test_remove_unknown_id_fails_and_keeps_tasks(todo):
    a = todo("add", "a").stdout.strip()
    assert todo("remove", "999", check_ok=False).returncode != 0
    assert _list(todo) == [f"{a} [ ] a"]


def test_non_numeric_id_fails_cleanly(todo):
    todo("add", "a")
    proc = todo("done", "abc", check_ok=False)
    assert proc.returncode != 0 and "Traceback" not in proc.stderr


def test_add_without_text_fails(todo):
    assert todo("add", check_ok=False).returncode != 0
    assert _list(todo) == []


def test_unknown_command_fails(todo):
    assert todo("frobnicate", check_ok=False).returncode != 0


def test_no_command_fails(todo):
    assert todo(check_ok=False).returncode != 0
