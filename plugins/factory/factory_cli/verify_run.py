"""`factory verify`: blocking gate. Lock, fail-on-base, project checks, then the verdict.

Every base side runs on the fair base (fair_base.py): the project's own checkout with the
change's files put back, for the length of one command, to the commit the run's own change starts
from (unmerged.own_start), then restored. Frozen examples and change tests keep the change's test
files there; a project check's base run and the clean base of a narrowed Go test put the tests back too.

By default pytest and go test commands are aimed at the change's tests and the tests related
to the changed files (verify_scope.py); their whole suite runs last, when it is quick (quick_suite.py),
or whatever it takes with --whole-suite or checks.whole_suite. Any other runner cannot be aimed, so its
configured command runs as before and the result says the scope fell back. The tier is computed and
reported; only a protected path parks.

A project check that fails on the change runs again, whole, on the base. Red there too is
`inconclusive`: listed in the result, never a pass, never discrimination. The exception is a
pytest or `go test` run whose base run reached its end: a test that fails on the change and that
the base run records as passed, or that is not on the base, is a regression (see failing_units).

The same command runs against the base tree and the change. An example that passes on
the base does not discriminate: the verdict is fail, and the example file is left
alone. The reviewer is not invoked. The result says when a reviewer would be advisory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shlex
import stat
import tempfile
from collections.abc import Callable
from contextlib import nullcontext
from pathlib import Path

from factory_cli import (
    assume, binding, config, facts, failing_units, fair_base, feature_select, features, findings, lanes, leftovers, overturned, planted,
    principle_checks, profile, proof, quick_suite, retire, review, runs, setup_commit, shell, tally, tickets, tier, unmerged, verify_scope,
)
from factory_cli.verify_brief import park_brief, verdict_brief
from factory_cli.verify_shell import run_check as run_shell  # every command that verify runs itself is a recorded check
from factory_cli.common import Context, FactoryError
from factory_cli.verify_examples import (  # noqa: F401 (re-exported: land, regress, findings, tests)
    EXAMPLE_TIMEOUT, _Base, _frozen_examples, _item, _timeout, example_command, keeps_behaviour, run_example,
)
from factory_cli.verify_judge import (  # noqa: F401 (re-exported for tests and land)
    _change_files, _change_tests, _commit_files, _go_whole, _judge_change, _judge_configured,
    _judge_units, _lay_there, _limits, _names_no_test, _needs_discrimination, _outcome, _own_tests, _regression, _repro_judge,
    _reproduction, _tried, _tries, _unrun,
)


FALLBACK = "scope fell back to the configured command (this runner cannot be aimed at files)"


def _narrowed(
    check: str, command: str, whole: str, base: _Base, timeout: int,
    judge: Callable[[str, dict, dict], dict], before_sha: str | None = None,
    observe: Callable[[str], None] | None = None,
) -> dict:
    """Judge a narrowed Go change test, once exit codes show the package's other tests allow it.

    The package also runs whole on the change. Green there: the narrowed result stands, unless the
    narrowed run fails alone (a test that needs an earlier one), when the package is judged whole on
    both sides, as before narrowing. Red there while the narrowed run passed: the package runs whole
    on a clean base (the changed tests put back too), since the changed tests are red on the
    "before" side by design. Green or missing on that clean base is a fail; red there too, the
    narrowed result stands. before_sha names the "before" side's commit (a reproduction commit);
    the clean base is always base.sha.
    """
    project = base.ctx.project
    keep = before_sha is None

    def before_run(cmd: str) -> dict:
        return base.run(cmd, timeout, keep_tests=keep, sha=before_sha)

    before = before_run(command)
    if observe:
        observe(command)
    after = run_shell(command, project, timeout)
    if before["result"] == "error" or after["result"] == "error":
        return judge(command, before, after)
    if observe:
        observe(command)
    head_whole = run_shell(whole, project, timeout)
    if head_whole["result"] == "error":
        return _item(check, whole, "error", f"change {head_whole['detail']}")
    if after["code"] != 0:
        if head_whole["code"] == 0:
            if observe:
                observe(command)
            return judge(whole, before_run(whole), head_whole)
        return judge(command, before, after)
    if head_whole["code"] == 0:
        return judge(command, before, after)
    detail, code = head_whole["detail"], head_whole["code"]
    if not base.has_go(whole.rsplit(" ", 1)[1]):
        return _item(check, whole, "fail", f"fails on the change, run whole, and is not on the base (exit {code}): {detail}")
    base_whole = base.run(whole, timeout, keep_tests=False)
    if base_whole["result"] == "error":
        return _item(
            check, whole, "fail",
            f"fails on the change, run whole; the base run did not finish ({base_whole['detail']}): {detail}",
        )
    if base_whole["code"] == 0:
        return _item(
            check, whole, "fail",
            f"passes on the base, fails on the change, run whole (base exit 0, change exit {code}): {detail}",
        )
    return judge(command, before, after)


def _sides(command: str, commands: list[str], before: Callable[[str], dict], project: Path, timeout: int,
           wholes: dict[str, dict], observe: Callable[[str], None] | None = None) -> tuple[str, dict, dict] | None:
    """(command, its run before, its run on the change) to judge. For a pytest run of one file that is red and names no
    failing test, the recorded command stands in, whole on both sides, when it is green on the change: a red whole run
    proves nothing, so the failure of the file stands. None when that whole run was judged already, for another file."""
    first = before(command)
    if observe:
        observe(command)
    after = run_shell(command, project, timeout)
    recorded = _names_no_test(command, commands, after)
    if not recorded:
        return command, first, after
    judged = recorded in wholes
    if not judged and observe:
        observe(recorded)
    whole = wholes.setdefault(recorded, {} if judged else run_shell(recorded, project, timeout))
    if whole["code"] != 0:
        return command, first, after
    if judged:
        return None
    if observe:
        observe(recorded)
    return recorded, before(recorded), whole


def _unconfirmed_files(root: Path, tries: dict[str, list[str]], attempted: set[str], wrappers: set[str]) -> list[str]:
    """An opaque command can turn green without ever loading a particular changed test."""
    if not wrappers:
        return []
    paths = list(tries)
    direct = set()
    for cmd in wrappers:
        segments = shell.segments(cmd)
        if len(segments) != 1:
            continue
        words = shell.unredirected(segments[0])
        if failing_units.runner_argv(words) == "pytest":
            direct.update(words[i].split("::")[0].removeprefix("./") for i in verify_scope.pytest_paths(words, root))
        elif len(words) == 2 and words[0] in ("sh", "bash", "node"):
            direct.add(words[1].removeprefix("./"))
        else:
            prefix = words[:3] if words[1:2] == ["-B"] else words[:2]
            direct.add(proof.direct_script(shlex.join(prefix), paths))
    return sorted(path for path, forms in tries.items()
                  if (used := attempted.intersection(forms)) and used <= wrappers
                  and path not in direct and facts.named_test(path, root))


def _test_inputs(project: Path, paths: list[str]) -> dict[str, str]:
    """Compare regular file contents and link destinations without opening a link target."""
    def content(name: str) -> str:
        target = project / name
        if fair_base._in_the_way(project, name):
            return "absent"
        if target.is_symlink():
            try:
                return f"link:{target.readlink()}"
            except OSError:
                return "absent"
        return facts.sha256(target)

    return {name: content(name) for name in paths}


def _mode_only_test(base: _Base, name: str, digest: str) -> bool:
    """A check toggling execute permission on a clean test adds no test of the change."""
    project = base.ctx.project
    try:
        if fair_base._in_the_way(project, name):
            return False
        local = (project / name).lstat().st_mode
        if not stat.S_ISREG(local):
            return False
        mode = fair_base._entry(base.sha, name, project)
        if mode not in ("100644", "100755") or bool(local & stat.S_IXUSR) == (mode == "100755"):
            return False
        return hashlib.sha256(fair_base.checked_out(project, base.sha, name, mode)).hexdigest() == digest
    except (OSError, FactoryError):
        return False


def _change_test_evidence(
    ctx: Context, base: _Base, commands: list[str], timeout: int, head_runs: dict[str, dict], initial: dict[str, str],
) -> tuple[list[dict], list[str], list[str]]:
    """Run the tests the run's own change adds or edits on the fair base, test files kept, and on the change: each file
    with every recorded command that can run it, until one is red before and green now (_tries, _tried).

    A command equal to a configured one that names none of the changed files is the whole
    suite: the runner cannot be aimed at the files, so the scope falls back to the configured
    command. Only the last such run can stand in for the very next project check.
    """
    files = _own_tests(base)
    current = _test_inputs(ctx.project, files)
    changed = None
    if current != initial:
        for name in current.keys() - initial.keys():
            if _mode_only_test(base, name, current[name]):
                del current[name]
        files = list(current)
        changed = min((path for path in initial.keys() | current.keys() if initial.get(path) != current.get(path)), default=None)
    tries = _tries(commands, files, ctx.project)
    wholes: dict[str, dict] = {}
    attempted: set[str] = set()
    wrappers: set[str] = set()
    targets: dict[str, list[str]] = {}
    for path, forms in tries.items():
        for form in forms:
            targets.setdefault(form, []).append(path)

    def observe(command: str) -> None:
        # A previous command or the base side can replace the upcoming test. Only a whole fallback needs all files.
        nonlocal changed
        if changed is None:
            seen = _test_inputs(ctx.project, targets.get(command, files))
            changed = next((path for path, digest in seen.items() if initial.get(path) != digest), None)

    def judge(command: str) -> dict | None:
        # A later command can regenerate files read by this check.
        head_runs.clear()
        if attempted:
            observe(command)
        attempted.add(command)
        whole = _go_whole(command)
        if whole:
            return _narrowed("change-test", command, whole, base, timeout, _judge_change, observe=observe)
        sides = _sides(command, commands, lambda run: base.run(run, timeout, check=True), ctx.project, timeout, wholes, observe)
        if sides is None:
            return None
        command, before, after = sides
        is_suite = command in commands and not any(path in command for path in files)
        judged = _judge_change(command, before, after, is_suite)
        if command in commands and (judged["result"] == "pass" or judged.get("passed_both")):
            runner = facts.runner_of(command, ctx.project)
            if runner in ("unknown", "npm-script") or (runner == "pytest" and failing_units.runner(command) != "pytest"):
                wrappers.add(command)
        if is_suite:
            head_runs[command] = after
            judged["detail"] = f"{FALLBACK}; {judged['detail']}"
        return judged

    evidence = _unrun(tries, "change-test", ctx.project, commands) + _tried(tries, judge)
    focused = {row["command"] for row in evidence if row["result"] == "pass"} - set(commands)
    paths = {path for path, forms in tries.items() if path.endswith(".py") and focused.intersection(forms)}
    uncertain = _unconfirmed_files(ctx.project, tries, attempted, wrappers)
    outside = verify_scope.outside_targets(ctx.project, commands, paths)
    if outside:
        separate = {cmd for path in outside for cmd in tries[path] if cmd in focused}
        for row in evidence:
            if row["command"] in separate:
                row["outside_test_paths"] = True
    # A command may weaken an already edited test and the temporary test can put itself back before cleanup.
    if changed is not None:
        evidence.append(_item("change-test", "", "fail", f"Test changed after selection: {changed}. "
                              "Keep the tests stable and verify the intended change again."))
    return evidence, uncertain, outside


def _bug_repro(
    ctx: Context, base: _Base, commands: list[str], timeout: int, have_examples: bool,
) -> list[dict]:
    """A bug's reproduction commit: its tests fail on that commit and pass on the change.

    The "before" side is the project with every changed file put back to the reproduction commit.
    """
    ticket, base_sha = base.ticket, base.sha
    if tickets.judged_as(ctx, ticket) != "bug":
        return []
    sha = _reproduction(ctx.project, base_sha, ticket)
    if sha is None:
        if proof.documentation(ctx.project, base_sha):
            return []  # a slip in a document has no test to reproduce it: proof.absent says that only documentation changed
        if have_examples:
            return [_item("bug-repro", "", "skipped", "frozen examples are the discriminating check")]
        return [_item("bug-repro", "", "fail", "no reproduction commit")]
    files = _commit_files(ctx.project, sha)
    leaked = [path for path in files if not path.startswith(".factory/") and not fair_base.testish(path, ctx.project)]
    evidence = []
    if leaked:
        evidence.append(_item(
            "bug-repro", "", "fail",
            "reproduction commit changes non-test files: " + ", ".join(leaked[:5]),
        ))
    tries = _tries(commands, files, ctx.project) or {"": commands[:1]}  # a commit without a test file: the first command, whole
    if not any(tries.values()):
        evidence.append(_item("bug-repro", "", "fail", "reproduction commit adds no test to run"))
        return evidence
    wholes: dict[str, dict] = {}

    def judge(command: str) -> dict | None:
        whole = _go_whole(command)
        if whole:
            return _narrowed("bug-repro", command, whole, base, timeout, _repro_judge, before_sha=sha)
        sides = _sides(command, commands, lambda run: base.run(run, timeout, keep_tests=False, sha=sha, check=True), ctx.project, timeout, wholes)
        return _repro_judge(*sides) if sides is not None else None

    return evidence + _unrun(tries, "bug-repro", ctx.project, commands) + _tried(tries, judge)


def _scoped_tests(
    ctx: Context, base: _Base, timeout: int, change_tests: list[str], head_runs: dict[str, dict],
    commands: list[str] | None = None,
) -> list[dict]:
    """The default test check. pytest and go test are narrowed to the tests related to the changed
    files; any other runner cannot be aimed at files, so its configured command runs as before."""
    if commands is None:
        commands = verify_scope.commands(ctx, "test")
    if not commands:
        return [_item("test", "", "skipped", "no command is configured")]
    planned, unaimed = verify_scope.aimed(commands, ctx.project, base.sha, change_tests)
    if not planned and not unaimed:
        return [_item("test", "", "skipped", "no test is related to the changed files by its name or an import")]
    evidence = _configured(ctx, "test", timeout, base, head_runs, planned + unaimed)
    for item in evidence:
        if item["command"] in unaimed:
            item["detail"] = f"{FALLBACK}; {item['detail']}"
    return evidence


def _quick_suite(ctx: Context, base: _Base, timeout: int, head_runs: dict[str, dict],
                 checks: dict | None = None) -> list[dict]:
    """The whole suite, last, when it is quick (quick_suite.py)."""
    return quick_suite.evidence(ctx, head_runs, lambda command: _configured(
        ctx, "test", timeout, base, head_runs, [command])[0], checks)


def _configured(
    ctx: Context, key: str, timeout: int, base: _Base, head_runs: dict[str, dict],
    commands: list[str] | None = None,
) -> list[dict]:
    """Run each command on the change. One that fails runs again on a clean fair base."""
    if commands is None:
        commands = verify_scope.commands(ctx, key)
    if not commands:
        return [_item(key, "", "skipped", "no command is configured")]
    evidence: list[dict] = []
    failed: list[tuple[int, str, dict]] = []
    for command in commands:
        # A preview seen before the previous command need not match its export.
        previous = head_runs.get(command) if not evidence else None
        outcome = previous or run_shell(command, ctx.project, timeout)
        if key == "test":
            head_runs[command] = outcome  # read by the recipe backstop after the gate
        detail = outcome["detail"] or f"exit {outcome['code']}"
        if outcome["result"] == "error":
            evidence.append(_item(key, command, "error", detail))
        elif outcome["code"] == 0 and key == "test" and (reason := tally.empty_reason(outcome)):
            evidence.append(_item(key, command, "skipped", f"exit 0, {reason}"))
        elif outcome["code"] == 0:
            evidence.append(_item(key, command, "pass", detail))
        else:
            failed.append((len(evidence), command, outcome))
            evidence.append(_item(key, command, "fail", detail))
    if failed:
        files = _change_files(ctx.project)  # read before the window: it lists the change's tree
        for index, command, outcome in failed:
            with base.window(keep_tests=False):
                before = _base_run(key, command, ctx.project, timeout, fair_base.base_env(ctx))
            judged = _judge_units(key, command, before, outcome, base, files)
            evidence[index] = judged or _judge_configured(key, command, before, outcome)
    return evidence


def _base_run(key: str, command: str, tree: Path, timeout: int, env: dict[str, str] | None = None) -> dict:
    """The base run of a failing check. For a test runner failing_units reads, it also lists passes.

    The flag goes on the command line (failing_units.base_command), so no process a test starts
    inherits it. A flagged run that exits with anything but 0 or 1 may be the runner refusing the
    flag (pytest -p no:terminal has no -r): the command then runs again as configured, and that run
    is the base.
    """
    kind = failing_units.runner(command) if key == "test" else None
    flagged = failing_units.base_command(kind, command) if kind else command
    before = run_shell(flagged, tree, timeout, env)
    if flagged != command and before["result"] != "error" and before["code"] not in (0, 1):
        return run_shell(command, tree, timeout, env)
    return before


def _park_approval(ctx: Context, ticket: str, session: str, reasons: list[str], stored: str) -> dict:
    question = "The approved scope changed. Which revised plan should be proposed?"
    plan = None
    if reasons:
        question = (f"The diff touches a protected path ({'; '.join(reasons)[:400]}). Approve the change, or say to rescope."
                    + setup_commit.for_good(ctx))
        plan = "Review protected changes: " + "; ".join(reasons)
    record = runs.advance(ctx, ticket, "parked", session, "protected path in the diff" if plan else "scope changed",
                          question, plan=plan)
    return {
        **({"plan_request": record["plan_request"]} if plan else {}),
        "brief": park_brief(ticket, session, question), "ticket": ticket, "session": session,
        "verdict": None, "phase": record["phase"], "tier": stored, "reviewer": "skipped", "limits": "skipped",
        "reasons": reasons, "inconclusive": [], "evidence": [],
    }


def verify(ctx: Context, ticket: str, session: str, timeout: int | None, whole_suite: bool = False,
           same_behaviour: bool = False) -> dict:
    """Run the gate to completion and write the verdict. Blocks; no subagent."""
    ticket = runs._check_ticket(ticket)
    same_behaviour = same_behaviour or keeps_behaviour(ctx, ticket)
    recovered = fair_base.recover(ctx)  # a base run killed mid-window left the change reverted
    settings = config.load(ctx)
    original_checks = settings.get("checks", {})
    whole_suite = verify_scope.whole_suite(ctx, whole_suite, original_checks)
    project_timeout = _timeout(ctx, timeout, original_checks)
    example_timeout = min(EXAMPLE_TIMEOUT, project_timeout)
    record = runs.load(ctx, ticket)
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{ticket}'; run `factory begin` first")
    runs._check_session(ctx, ticket, session)
    unmerged.require_branch(ctx, record)  # before anything is judged or moved: this tree may be another run's
    unmerged.require_ticket(ctx, ticket)
    tickets.require_lock(ctx, record)
    again = _again(ctx, ticket, session, record) if record["phase"] == "integrate" else None
    if record["phase"] not in ("build", "verify", "integrate"):
        raise FactoryError(
            "wrong_phase",
            f"run '{ticket}' is in {record['phase']}; factory verify runs from build, after the edit",
        )
    loose = proof._changed(ctx.project, "HEAD")
    unmerged.require_own(ctx, record, loose, session)
    locked = _lock_item(ctx, ticket)
    if again:  # every question that can refuse is answered: only now the pass goes, and a refusal changes nothing
        record = runs.advance(ctx, ticket, "build", session, again, None)
    tier_result = tier.compute(ctx, ticket)  # reported, sets the reviewer; only a protected path parks
    record = runs.load(ctx, ticket) or record
    protected = [reason for reason in tier_result["reasons"] if reason.startswith("protected path")]
    if (protected or record.get("approved_plan")) and not runs.approved(ctx, record):
        if record["phase"] == "build":
            return _park_approval(ctx, ticket, session, protected, record["tier"])
        evidence = [_item("approval", "", "error", "Resume and propose the current scope for approval before checks")]
        return _finish(ctx, ticket, session, "mismatch", evidence, tier_result["reasons"])
    if record["phase"] == "build":
        record = runs.advance(ctx, ticket, "verify", session, "factory verify", None)
    else:
        record = runs.log_event(ctx, ticket, session, assume.VERIFYING, None)

    if tickets.lock_path(ctx, ticket).is_file():
        locked = _lock_item(ctx, ticket)  # read the current lock after the transition excludes undo
    evidence: list[dict] = []
    if recovered is not None:
        evidence.append(_item("base-revert", "", "skipped", fair_base.told(recovered)))
    if locked:
        evidence.append(locked)
    if locked and locked["result"] == "fail":
        return _finish(ctx, ticket, session, "mismatch", evidence, list(tier_result["reasons"]))

    with leftovers.watched(ctx, evidence):  # the gate's own runs change no file of the change
        recipe = profile.ensure_fresh(ctx)  # before any base window; None without a recipe
        base = _Base(ctx, ticket, unmerged.own_start(ctx, record))
        paths = feature_select.changed_files(ctx.project, base.sha)
        mapped = features.load(ctx) or {}
        selected = feature_select.select_change(ctx, base.sha, mapped, paths)
        inputs = binding.snapshot(paths, original_checks, selected, base.sha if mapped and paths else None)
        change_tests = _own_tests(base)
        test_inputs = _test_inputs(ctx.project, change_tests)
        examples = []
        if locked is None:
            with lanes.mirrored(ctx, [ticket]):
                examples = _frozen_examples(ctx, base, example_timeout)
        evidence.extend(examples)
        partial = runs.example_skips(ticket, examples)
        unconfirmed = [e["check"] for e in examples if e["command"] and e["result"] == "skipped"
                       and not e.get("passed_both")]
        count = len(unconfirmed)
        gap = (f"{count} frozen example{'s' if count != 1 else ''} lacked a passing test summary on at least one revision"
               if count else "")
        test_commands = verify_scope.commands(ctx, "test", original_checks)
        ran_example = any(
            item["check"] not in ("verify-lock",) and item["command"] and item["result"] != "skipped"
            for item in examples
        )
        evidence.extend(_regression(ctx, ticket, example_timeout, base))
        evidence.extend(feature_select.verify_evidence(ctx, base, project_timeout, selected))
        evidence.extend(_bug_repro(ctx, base, test_commands, example_timeout, have_examples=ran_example))
        head_runs: dict[str, dict] = {}
        tested, uncertain, outside = _change_test_evidence(
            ctx, base, test_commands, project_timeout, head_runs, test_inputs,
        )
        evidence.extend(tested)
        unproven = _needs_discrimination(evidence)
        missing = None
        if unproven and not same_behaviour:
            lay = _lay_there(base)
            missing = proof.absent(ctx.project, base.sha, lay)
            evidence.append(missing)
        if whole_suite:
            evidence.extend(_configured(ctx, "test", project_timeout, base, head_runs, test_commands))
        else:
            evidence.extend(_scoped_tests(ctx, base, project_timeout, change_tests, head_runs, test_commands))
        if missing and missing["result"] == "fail" and not change_tests:
            proof.explain_script(ctx.project, missing, paths, lay, evidence)
        if unproven and same_behaviour:
            claim = proof.unchanged(base, evidence, project_timeout)
            if claim["result"] == "skipped":
                claim.update(partial)
                if gap:
                    claim["unconfirmed_examples"] = count
            evidence.append(claim)
        lint = verify_scope.commands(ctx, "lint", original_checks)
        evidence.extend(_configured(ctx, "lint", project_timeout, base, {}, lint))
        enforced, principles, rules = principle_checks.evidence(ctx, base, project_timeout)
        evidence.extend(enforced)
        evidence.extend(findings.evidence(ctx, runs.load(ctx, ticket) or record, base, project_timeout))
        if not whole_suite and _outcome(evidence) == "pass":
            evidence.extend(_quick_suite(ctx, base, project_timeout, head_runs, original_checks))
        undone = None
        if _outcome(evidence) == "pass":  # a list for the report, never part of the verdict
            undone, compared = overturned.found(base, test_commands, project_timeout)
            undone = retire.lines(ctx, ticket) + undone, compared
    _lifts(evidence, project_timeout, ticket, session)
    outcome = _outcome(evidence)  # after the block: a file that could not be put back is an error
    result = _finish(ctx, ticket, session, outcome, evidence, list(tier_result["reasons"]), undone, rules, inputs,
                     uncommitted=any(not path.startswith("../") for path in loose), uncertain=uncertain, outside=outside)
    if partial:
        result.update(partial)
        result["brief"] += f" {assume.example_skips(partial).capitalize()}."
    if unconfirmed:
        result["unconfirmed_examples"] = unconfirmed
        result["brief"] += f" {gap}. See unconfirmed_examples."
    if mapped:
        from factory_cli import feature_evidence

        result["feature_checks"] = feature_evidence.summary(selected, evidence)
        skipped = result["feature_checks"]["link_checks"].get("skipped", 0)
        if same_behaviour and result["verdict"] == "pass" and skipped:
            result["brief"] += (f" {skipped} assigned link check{'s' if skipped != 1 else ''} skipped. "
                                f"Inspect `factory feature evidence {ticket}` before claiming unchanged behaviour.")
        if selected.get("moves") and result["verdict"] == "pass":
            from factory_cli import feature_sync

            options = settings.get("features")
            enabled = isinstance(options, dict) and options.get("sync_moves") is True
            result["feature_checks"]["sync"] = feature_sync.after_pass(ctx, base.sha, selected, enabled=enabled)
    if result["verdict"] == "fail":
        from factory_cli import improve

        if hint := improve.on_failure(ctx, ticket, evidence):
            result["improvement"] = hint
    result["principles"] = principles
    for gap in principles["coverage_gaps"]:
        result["brief"] += (f" Checks for {', '.join(gap['previous'])} no longer apply. "
                            f"Replacement {gap['principle']} is advisory. {gap['action']}")
    if recipe is not None:
        result["recipe"] = {**recipe, "backstop": profile.backstop(ctx, head_runs)}
        configured = config.load(ctx).get("checks", {})
        checks = [(kind, c) for kind in ("test", "lint") for c in configured.get(kind, []) if isinstance(c, str)]
        unproven = planted.unproven(profile.load(ctx), checks)
        result["unproven_checks"] = [command for _, command in unproven]
        if unproven:
            labels = ", ".join(f"{kind} {command}" for kind, command in unproven)
            result["brief"] += f" Advisory. No recorded detection of a planted fault for {labels}."
    return result


def _lifts(evidence: list[dict], limit: int, ticket: str, session: str) -> None:
    """A check that ran out of time says what lifts the limit: the park's question quotes it (runs._apply_verdict), and an
    answer alone leads to the same park."""
    for entry in evidence:
        if entry["result"] == "error" and f"timeout after {limit}s" in entry["detail"]:
            entry["detail"] += f"; a longer limit: factory verify {ticket} --session {session} --timeout N, or checks.timeout_seconds"


def _lock_item(ctx: Context, ticket: str) -> dict | None:
    """What the lock says: skipped for a ticket with no frozen examples, a fail when they are not what was frozen, None
    when they are. Asked before the run moves, since a lock that cannot be read is a refusal."""
    command = f"factory verify-lock {ticket}"
    try:
        lock = tickets.verify(ctx, ticket)
    except FactoryError as exc:
        if exc.code != "no_lock":
            raise
        tickets.require_no_draft(ctx, ticket)
        return _item("verify-lock", command, "skipped", "no examples.lock")
    mismatches = ", ".join(f"{found.get('path')} {found.get('reason')}" for found in lock.get("mismatches", []))
    return None if lock["ok"] else _item("verify-lock", command, "fail", mismatches or "mismatch")


def _again(ctx: Context, ticket: str, session: str, record: dict) -> str:
    """Why a verified run is verified again: its pass no longer covers the patch in the tree or the examples frozen for it,
    or a line was struck since. Refused when none of that is so. It moves nothing: verify may still refuse."""
    try:
        binding.check(ctx, record)
    except FactoryError as exc:
        if exc.code not in ("patch_changed", "unbound_verdict"):
            raise
        return f"verify again: {exc.code}"
    if assume.unheld(record, ctx):  # seal waits for this pass, also when the patch held the rule already
        return "verify again: a line was struck"
    raise FactoryError("wrong_phase", f"run '{ticket}' is in integrate and its pass covers this exact patch; "
                       f"next is {runs.before_close(record)}factory seal {ticket} --session {session}, not another verify")


def _record(ctx: Context, ticket: str, session: str, outcome: str, evidence: list[dict], rules: dict | None,
            inputs: dict | None, uncertain: list[str] | None = None) -> dict:
    path: str | None = None
    try:
        handle = tempfile.NamedTemporaryFile("w", suffix=".json", prefix="factory-evidence-", delete=False)
        path = handle.name
        with handle:
            json.dump(evidence, handle)
        return runs.verdict(ctx, ticket, session, outcome, path, rules=rules, inputs=inputs, uncertain=uncertain)
    finally:
        if path is not None:
            Path(path).unlink(missing_ok=True)


def _finish(ctx: Context, ticket: str, session: str, outcome: str, evidence: list[dict], reasons: list[str],
            undone: tuple[list[str], bool] | None = None, rules: dict | None = None, inputs: dict | None = None,
            *, uncommitted: bool = False, uncertain: list[str] | None = None, outside: list[str] | None = None) -> dict:
    try:
        with retire.current_failures(ctx, ticket, session, evidence) if outcome == "fail" else nullcontext():
            record = _record(ctx, ticket, session, outcome, evidence, rules, inputs, uncertain)
    except FactoryError as exc:
        if exc.code not in ("unbound_verdict", "approval_required"):
            raise
        approval = exc.code == "approval_required"
        evidence.append(_item("approval" if approval else "bind", "", "error", exc.message))
        outcome = "mismatch" if approval else "environment"
        record = _record(ctx, ticket, session, outcome, evidence, rules, inputs)
    stored = record.get("tier", "low")
    limits, start = _limits(ctx, record) if record["phase"] == "integrate" else ("skipped", "")
    if limits == "advisory":
        runs.log_event(ctx, ticket, session, assume.DUE, {"base": start})  # so a list nobody makes is reported as missing
    earlier, compared = undone if undone and record["phase"] == "integrate" else ([], True)
    if earlier or not compared:
        runs.log_event(ctx, ticket, session, assume.OVERTURNED, {assume.OVERTURNED: earlier, "compared": compared})
    inconclusive = [
        f"{item['check']}: {item['command']}" for item in evidence if item["result"] == "inconclusive"
    ]
    reviewer = "advisory" if record["phase"] == "integrate" and review.due(ctx, record) else "skipped"
    since = review.read(ctx, record) if reviewer == "advisory" else ""
    parts = review.parts(ctx, evidence) if reviewer == "advisory" and not since else []
    unconfirmed = uncertain if outcome == "pass" and uncertain else []
    focused = outside if outcome == "pass" and outside else []
    return {
        **({"review_tree": (binding.latest(record) or {}).get("tree", "")} if reviewer == "advisory" else {}),
        **({"unconfirmed_change_tests": unconfirmed} if unconfirmed else {}),
        **({"focused_only_tests": focused} if focused else {}),
        "brief": verdict_brief(ticket, session, outcome, record, evidence, reviewer, limits, start, earlier,
                               retire.hint(ctx, ticket, session, evidence), since, parts, ctx=ctx,
                               uncommitted=uncommitted, unconfirmed=unconfirmed, focused=focused),
        "ticket": ticket, "session": session, "verdict": outcome, "phase": record["phase"],
        "tier": stored, "reviewer": reviewer, "review_since": since, "review_parts": parts, "limits": limits, "limits_base": start,
        "reasons": reasons, "inconclusive": inconclusive, "overturned": earlier, "evidence": evidence,
    }


def _handle(args: argparse.Namespace, ctx: Context) -> dict:
    """A SIGTERM or SIGHUP ends verify as it ends a shell command, once its test run is stopped and the tree is back."""
    with fair_base.signals():
        try:
            return verify(ctx, args.ticket, args.session, args.timeout, args.whole_suite, args.same_behaviour)
        except fair_base.Interrupted as exc:
            raise SystemExit(128 + exc.signum) from exc


def register(sub: argparse._SubParsersAction) -> None:
    """Add `verify ID --session S`."""
    parser = sub.add_parser(
        "verify",
        help="block, run the lock, examples and checks, and write the verdict",
    )
    parser.add_argument("ticket", help="ticket id")
    parser.add_argument("--session", required=True, help="the claiming session id")
    parser.add_argument("--timeout", type=int, help="seconds for each project check; default checks.timeout_seconds")
    parser.add_argument(
        "--whole-suite", action="store_true",
        help="run the configured test commands whole; default: the change's tests and related tests",
    )
    parser.add_argument(
        "--same-behaviour", action="store_true",
        help="nobody can notice this change, such as a refactoring: with no test that fails without it, one of the changed "
             "code that passes before and after stands in, and the report says so",
    )
    parser.set_defaults(func=_handle)
