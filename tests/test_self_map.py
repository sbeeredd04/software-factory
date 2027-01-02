"""Check the repository's own map without executing commands stored in project data."""

import shlex

from conftest import PLUGIN, REPO
from factory_cli import feature_select, features
from factory_cli.common import Context


def repository_map():
    entries = features.load(Context(project=REPO, plugin_root=PLUGIN))
    assert entries, "Use factory feature to maintain .factory/features.json"
    return entries


def test_map_names_real_sources_and_focused_checks():
    guide = (REPO / "FEATURES.md").read_text()
    commands = set()
    for fid, entry in repository_map().items():
        assert f"`{fid}`" in guide, fid
        assert entry["files"] and entry["tests"], fid
        for name in entry["files"]:
            path = REPO / name
            assert path.resolve().is_relative_to(REPO) and path.exists(), (fid, name)
        selected = set()
        for command in entry["tests"]:
            assert command not in commands, (fid, command)
            commands.add(command)
            args = shlex.split(command)
            if args[:3] == ["python3", "-B", "scripts/skill_lint.py"]:
                assert len(args) == 4 and (REPO / args[3] / "skills").is_dir(), fid
                continue
            assert args[:7] == ["python3", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider"], fid
            assert args[7:], fid
            for node in args[7:]:
                name, _, test = node.partition("::")
                assert name in entry["files"] and name.startswith("tests/test_"), (fid, name)
                selected.add(name)
                if test:
                    assert f"def {test}(" in (REPO / name).read_text(), (fid, test)
        listed = {name for name in entry["files"] if name.startswith("tests/test_")}
        assert selected == listed, (fid, listed - selected)


def test_new_code_and_skill_directories_need_explicit_owners():
    graph = repository_map()
    owners = {name for entry in graph.values() for name in entry["files"]}
    sources = {path.parent for path in REPO.glob("plugins/*/skills/*/SKILL.md")}
    for pattern in ("plugins/*/factory_cli/**/*.py", "plugins/*/bin/*", "plugins/*/agents/*.md",
                    "plugins/*/hooks/*.json", "plugins/*/factory-module.json", "plugins/*/.claude-plugin/plugin.json",
                    "scripts/*.py", "scripts/*.sh"):
        sources.update(path for path in REPO.glob(pattern) if path.is_file())
    assert {str(path.relative_to(REPO)) for path in sources} - owners == set()
    references = [str(path.relative_to(REPO)) for path in REPO.glob("plugins/*/references/**/*") if path.is_file()]
    assert not feature_select.select(graph, references)["unmatched"]


def test_progress_reaches_the_assignment_and_its_status_view():
    result = feature_select.select(repository_map(), ["plugins/factory/factory_cli/progress.py"])
    assert result["touched"] == ["progress"]
    assert result["reasons"]["handoff"]["via"] == "progress"
    assert result["reasons"]["status"]["via"] == "progress"
    assert set(result["reasons"]) == {"progress", "handoff", "status"}


def test_feature_selection_reaches_verification_and_landing():
    result = feature_select.select(repository_map(), ["plugins/factory/factory_cli/feature_select.py"])
    assert {"features", "verify", "land", "review", "ship"} <= set(result["reasons"])
    assert result["reasons"]["review"]["via"] == "verify"
    assert "design" not in result["reasons"]


def test_app_check_and_shared_inputs_reach_their_consumers():
    graph = repository_map()
    for source, consumer in (
        ("references/app-check.md", "verify"),
        ("factory_cli/fuel.py", "queue"),
        ("factory_cli/authority.py", "pull-requests"),
        ("factory_cli/findings.py", "verify"),
    ):
        reached = feature_select.select(graph, ["plugins/factory/" + source])
        assert consumer in reached["selected"], source


def test_approved_guidance_flows_from_improve_to_the_next_start():
    result = feature_select.select(repository_map(), ["plugins/factory/factory_cli/improvement_proposal.py"])
    assert result["touched"] == ["improve"]
    assert result["reasons"]["start"]["via"] == "improve"


def test_named_relationship_checks_follow_the_declared_data_and_existing_reader_tests():
    from factory_cli import feature_link

    assignments = feature_link.declarations(repository_map())
    assert all(row["valid"] for row in assignments)
    assert {("intent", reader, "intent.rulings") for reader in ("queue", "verify", "runs", "land", "status", "unattended")} <= {
        (row["writer"], row["reader"], row["data"]) for row in assignments
    }
    assert {("intent", "verify", "principle.checks"),
            ("checks", "verify", "checks.config"),
            ("hosts", "hosts", "host.skills"),
            ("progress", "handoff", "progress.notes"),
            ("land", "runs", "run.landed"),
            ("intake", "verify", "examples.retired"), ("intake", "land", "examples.retired"),
            ("queue", "handoff", "queue.selection"), ("intake", "verify", "examples.lock"),
            ("queue", "start", "ticket.text"), ("queue", "runs", "ticket.text"), ("intake", "runs", "examples.lock"),
            ("start", "runs", "ticket.text"), ("queue", "intake", "ticket.text"),
            ("queue", "start", "queue.selection"), ("runs", "start", "run.claim"),
            ("start", "queue", "ticket.text"), ("queue", "queue", "ticket.text"),
            ("intent", "start", "intent.rulings"),
            ("verify", "progress", "run.verdict"), ("verify", "start", "run.verdict"),
            ("land", "queue", "run.merge_ready"),
            ("runs", "handoff", "run.jobs"), ("runs", "status", "run.jobs"), ("runs", "start", "run.jobs"),
            ("intent", "status", "intent.log"), ("handoff", "status", "handoff.brief"),
            ("intent", "unattended", "intent.switch"), ("verify", "unattended", "run.verdict"),
            ("queue", "unattended", "queue.selection"), ("queue", "status", "queue.selection"),
            ("queue", "runs", "queue.selection"),
            ("features", "verify", "feature.selection"), ("features", "land", "feature.selection"),
            ("verify", "land", "run.verdict"), ("verify", "improve", "run.verdict"), ("verify", "runs", "run.verdict"),
            ("intent", "improve", "intent.log"), ("improve", "improve", "intent.log"),
            ("intent", "handoff", "intent.log"), ("improve", "handoff", "intent.log"),
            ("intent", "start", "intent.log"), ("improve", "start", "intent.log")} <= {
        (row["writer"], row["reader"], row["data"]) for row in assignments
    }
