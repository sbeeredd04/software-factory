"""The Go change test is scoped to the test functions the changed _test.go files declare."""

from __future__ import annotations

from pathlib import Path

from factory_cli.verify_run import _repro_commands

GO = ["go test ./..."]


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


def test_a_go_test_command_the_reader_cannot_read_runs_each_package_whole(tmp_path: Path):
    files = _write(tmp_path, {"a/x_test.go": "package a\n\nfunc TestB(t *testing.T) {}\n"})
    for command in ("go test ./... 2>&1", "go test $(go list ./...)"):
        assert _repro_commands([command], files, tmp_path) == ["go test -count=1 ./a"]
