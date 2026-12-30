"""Ordinary calls register only their area. Keep help and usage identical to the full CLI."""

import argparse

import pytest

from test_sstack_startup import launch
from factory_cli import cli


def commands(parser):
    return next(a.choices for a in parser._actions if isinstance(a, argparse._SubParsersAction))


def test_each_command_selects_the_area_that_registers_it():
    full = commands(cli.build_parser())
    assert list(full) == list(cli.COMMAND_AREAS)
    for name, parser in full.items():
        areas = cli._areas([name])
        assert len(areas) == 1
        assert commands(cli.build_parser(areas))[name].format_help() == parser.format_help()


@pytest.mark.parametrize("args", [
    ["--help", "feature"], ["--project", "--help", "feature"], ["--proj", "status", "next", "--help"],
    ["--project=here", "features"], ["--project", "here", "typo"], ["feature", "typo"],
    ["feature", "show", "--help"], ["improve", "--brief", "--trial"], ["status", "--bogus"],
])
def test_help_and_usage_match_full_parser(args, capsys):
    def parse(parser):
        with pytest.raises(SystemExit) as exc:
            parser.parse_args(args)
        return exc.value.code, capsys.readouterr()

    assert parse(cli.build_parser(cli._areas(args))) == parse(cli.build_parser())


@pytest.mark.parametrize("args", [
    ["--project", ".", "feature", "parallel"], ["--project=.", "feature", "show"],
    ["next"], ["improve", "--brief"], ["status"],
])
def test_read_commands_skip_unrelated_imports(project, args):
    (project / "sitecustomize.py").write_text("""
import atexit
import sys

@atexit.register
def report_imports():
    with open("imports", "w") as stream:
        print(*sys.modules, file=stream)
""")
    result = launch(project, *args, PYTHONPATH=str(project), CLAUDE_PROJECT_DIR="")
    assert result.returncode == 0, result.stdout
    loaded = (project / "imports").read_text().split()
    assert "factory_cli.cli" in loaded
    assert "factory_cli.audit" not in loaded
    assert "factory_cli.verify_run" not in loaded
    if "feature" in args:
        assert "factory_cli.fair_base" not in loaded
