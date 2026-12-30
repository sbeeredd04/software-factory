"""Every command accepts --session (agents pass their session id to every factory call).

Live evals: factory setup, audit guide and audit collect refused --session as an unrecognized
argument, so the agent retried without it or gave up. Commands that take no session now ignore it.
"""

from __future__ import annotations

import argparse

import pytest

from factory_cli import cli as factory_cli


def leaves(parser, path=()):
    nested = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
    if not nested:
        yield path, parser
    for action in nested:
        for name, child in action.choices.items():
            yield from leaves(child, (*path, name))


@pytest.mark.parametrize("words", [("setup",), ("doctor",), ("audit", "guide", "setup"), ("audit", "collect", "setup")])
def test_a_command_without_a_session_accepts_and_ignores_it(cli, project, words):
    code, data, _ = cli(project, *words, "--session", "abc-123")
    assert not (data and data.get("error", {}).get("code") == "usage"), data


def test_every_command_accepts_session():
    missing = [" ".join(path) for path, parser in leaves(factory_cli.build_parser())
               if "--session" not in parser._option_string_actions]
    assert missing == []


def test_a_command_with_its_own_session_still_gets_it():
    args = factory_cli.build_parser().parse_args(["run", "claim", "t1", "--session", "s1"])
    assert args.session == "s1"
