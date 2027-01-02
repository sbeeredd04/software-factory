"""The Go change test is scoped to the test functions the changed _test.go files declare."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from factory_cli import verify_run
from factory_cli.verify_run import _go_whole, _tries

GO = ["go test ./..."]


def _repro_commands(commands: list[str], files: list[str], root: Path | None = None) -> list[str]:
    """Every command verify tries on these changed test files, each once."""
    return list(dict.fromkeys(command for tries in _tries(commands, files, root).values() for command in tries))


def _write(root: Path, files: dict[str, str]) -> list[str]:
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    return list(files)


def test_changed_files_in_one_package_share_one_scoped_command(tmp_path: Path):
    files = _write(tmp_path, {
        "a/x_test.go": "package a\n\nfunc TestB(t *testing.T) {}\nfunc ExampleA() {}\n",
        "a/y_test.go": "package a\n\nfunc FuzzC(f *testing.F) {}\nfunc TestMain(m *testing.M) {}\n",
    })
    assert _repro_commands(GO, files, tmp_path) == ["go test -count=1 -run '^(ExampleA|FuzzC|TestB)$' ./a"]


def test_a_changed_file_with_no_test_function_runs_its_package_whole(tmp_path: Path):
    files = _write(tmp_path, {
        "a/x_test.go": "package a\n\nfunc TestB(t *testing.T) {}\n",
        "a/helpers_test.go": "package a\n\nfunc helper() {}\n",
        "b/z_test.go": "package b\n\nfunc TestZ(t *testing.T) {}\n",
    })
    assert _repro_commands(GO, files, tmp_path) == [
        "go test -count=1 ./a", "go test -count=1 -run '^(TestZ)$' ./b",
    ]


def test_without_a_tree_to_read_each_package_runs_whole(tmp_path: Path):
    assert _repro_commands(GO, ["a/x_test.go", "x_test.go"]) == ["go test -count=1 ./a", "go test -count=1 ./"]


def test_a_missing_file_runs_its_package_whole(tmp_path: Path):
    assert _repro_commands(GO, ["a/gone_test.go"], tmp_path) == ["go test -count=1 ./a"]


def test_any_go_test_command_narrows_the_change_test(tmp_path: Path):
    files = _write(tmp_path, {"a/x_test.go": "package a\n\nfunc TestB(t *testing.T) {}\n"})
    for command in ("go test ./... 2>&1", "go test $(go list ./...)"):
        assert _repro_commands([command], files, tmp_path) == ["go test -count=1 -run '^(TestB)$' ./a"]


def test_go_whole_reads_back_only_a_narrowed_command():
    assert _go_whole("go test -count=1 -run '^(TestB)$' ./a") == "go test -count=1 ./a"
    assert _go_whole("go test -count=1 ./a") is None
    assert _go_whole("go test ./... 2>&1") is None


NARROW = "go test -count=1 -run '^(TestNew)$' ./a"
WHOLE = "go test -count=1 ./a"


def _narrowed(tmp_path: Path, monkeypatch, codes: dict[tuple[str, str], int], on_base: bool = True, *, observe=None):
    """Judge with run_shell answering codes[(command, side)]; side is base, head or clean."""
    calls = []

    def answer(command: str, side: str) -> dict:
        calls.append((command, side))
        if observe is not None and (command, side) == (WHOLE, "head"):
            (tmp_path / "cart_test.go").write_text("replacement")
        code = codes[(command, side)]
        return {"result": "pass" if code == 0 else "fail", "code": code, "detail": f"exit {code}", "output": ""}

    class FakeBase:
        """The fair base: a run with the tests kept is the base side, without them the clean base."""

        ctx = SimpleNamespace(project=tmp_path / "head")

        def run(self, command, timeout, keep_tests=True, sha=None):
            return answer(command, "base" if keep_tests else "clean")

        def has_go(self, package, sha=None):
            return on_base

    monkeypatch.setattr(verify_run, "run_shell", lambda command, cwd, timeout, env=None: answer(command, cwd.name))
    item = verify_run._narrowed("change-test", NARROW, WHOLE, FakeBase(), 60, verify_run._judge_change, observe=observe)
    return item, calls


def test_a_narrowed_pass_stands_when_the_package_is_green_on_the_change(tmp_path: Path, monkeypatch):
    codes = {(NARROW, "base"): 1, (NARROW, "head"): 0, (WHOLE, "head"): 0}
    item, calls = _narrowed(tmp_path, monkeypatch, codes)
    assert (item["command"], item["result"]) == (NARROW, "pass")
    assert not [call for call in calls if call[1] == "clean"]


def test_a_package_red_on_the_change_and_green_on_a_clean_base_fails(tmp_path: Path, monkeypatch):
    codes = {(NARROW, "base"): 1, (NARROW, "head"): 0, (WHOLE, "head"): 1, (WHOLE, "clean"): 0}
    item, _calls = _narrowed(tmp_path, monkeypatch, codes)
    assert (item["command"], item["result"]) == (WHOLE, "fail")
    assert item["detail"].startswith("passes on the base, fails on the change, run whole")


def test_a_package_red_on_a_clean_base_too_keeps_the_narrowed_result(tmp_path: Path, monkeypatch):
    codes = {(NARROW, "base"): 1, (NARROW, "head"): 0, (WHOLE, "head"): 1, (WHOLE, "clean"): 1}
    item, _calls = _narrowed(tmp_path, monkeypatch, codes)
    assert (item["command"], item["result"]) == (NARROW, "pass")


def test_a_package_missing_from_the_base_is_not_red_there(tmp_path: Path, monkeypatch):
    codes = {(NARROW, "base"): 1, (NARROW, "head"): 0, (WHOLE, "head"): 1}
    item, _calls = _narrowed(tmp_path, monkeypatch, codes, on_base=False)
    assert (item["command"], item["result"]) == (WHOLE, "fail")


def test_a_narrowed_run_failing_alone_is_judged_whole_on_both_sides(tmp_path: Path, monkeypatch):
    codes = {(NARROW, "base"): 1, (NARROW, "head"): 1, (WHOLE, "head"): 0, (WHOLE, "base"): 1}
    test = tmp_path / "cart_test.go"
    test.write_text("original")
    observed = []
    item, _calls = _narrowed(tmp_path, monkeypatch, codes, observe=lambda _: observed.append(test.read_text()))
    assert (item["command"], item["result"]) == (WHOLE, "pass")
    assert "replacement" in observed


def test_a_narrowed_run_failing_with_its_package_fails_without_a_clean_base(tmp_path: Path, monkeypatch):
    codes = {(NARROW, "base"): 1, (NARROW, "head"): 1, (WHOLE, "head"): 1}
    item, calls = _narrowed(tmp_path, monkeypatch, codes)
    assert (item["command"], item["result"]) == (NARROW, "fail")
    assert not [call for call in calls if call[1] == "clean"]
