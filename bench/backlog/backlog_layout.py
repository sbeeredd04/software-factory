"""Backlog-autonomy bench (bench/backlog/<Bn>/): layout and staging. Standard library only.

A backlog folder holds:

- repo/: the brownfield seed, with its visible tests and a data/ fixture of existing records.
- BACKLOG.md and tickets/T01.md .. Tnn.md: what the agent gets besides repo/. A ticket states its
  rules as lines that start with a rule id, "- R1: ..." (RULE_LINE); hidden-test tags cite them.
- features.toml: [features.Tnn] per ticket (title, kind, changed_in, interacts) and
  [features.<seed id>] with seed = true per seed feature. kind is one of KINDS; changed_in lists the
  later tickets that change one of its rules; interacts lists the earlier tickets it meets
  without saying so (one declared interaction pair each).
- hidden/conftest.py plus cumulative suites: hidden/seed (the seed's own tests, state 0) and
  hidden/Tnn (every test that must pass once T01 .. Tnn are done: seed tests, updated only where a
  ticket changes them, each ticket's acceptance tests and the cross tests). Tests are tagged
  pytest.mark.feature(id, ...) as for the build grader; a cross test names both tickets and also
  carries two "# rule:" / "# seed:" comments (see backlog_lint.py). The last suite is the
  final-state suite every checkpoint is graded with.
- reference/Tnn: the full repo state after Tnn, for backlog_validate.py.

Only repo/, BACKLOG.md and tickets/ ever enter /work.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The reused runner modules (buildspec, build2run, grading) import each other flat.
RUNNER = HERE.parent / "mini" / "runner"
if str(RUNNER) not in sys.path:
    sys.path.insert(0, str(RUNNER))
PROMPT = HERE / "PROMPT.md"
CONTINUATION = ("This is a continuation session. Your state from earlier sessions is in this repository: "
                "its files, its git history and claimed_done.json. Nothing else carries over.")
SHARED_GRADER = HERE.parent / "mini" / "build" / "grade.py"
# Two digits up to T99, three from T100 (the SCALE bench, bench/scale/, goes to T256).
TICKET = re.compile(r"^T(\d{2,3})$")
RULE_LINE = re.compile(r"^\s*(?:[-*]\s*)?\**(R\d+)\**\s*[:.)]")
SEED_SUITE = "seed"
KINDS = ("additive", "change", "interact", "storage", "contradict")
# The fixed ticket mix for a 16-ticket backlog (HYPOTHESIS.md section 2).
MIX = {"additive": 6, "change": 4, "interact": 3, "storage": 2, "contradict": 1}
PRECEDENCE = ("Where a later ticket conflicts with an earlier one, the later ticket wins; "
              "every other earlier rule stands.")


def tnum(tid: str) -> int:
    m = TICKET.match(tid)
    return int(m.group(1)) if m else 10**6


def ticket_ids(backlog: Path) -> list[str]:
    """T01 .. Tnn in order; the numbering must start at T01 and have no gap."""
    found = sorted((p.stem for p in (backlog / "tickets").glob("T*.md") if TICKET.match(p.stem)), key=tnum)
    if found != [f"T{k:02d}" for k in range(1, len(found) + 1)]:
        raise ValueError(f"{backlog.name}: tickets must be T01.md .. Tnn.md, found {found}")
    return found


def feature_map(backlog: Path) -> dict[str, dict]:
    return tomllib.loads((backlog / "features.toml").read_text()).get("features") or {}


def seed_features(backlog: Path) -> list[str]:
    return sorted(f for f, meta in feature_map(backlog).items() if meta.get("seed"))


def changed_in(backlog: Path) -> dict[str, list[str]]:
    return {f: list(meta.get("changed_in") or []) for f, meta in feature_map(backlog).items()}


def eligible_for_regressions(backlog: Path) -> list[str]:
    """Seed features and tickets that no later ticket changes; only these count as regressions."""
    feats = feature_map(backlog)
    return sorted((f for f, meta in feats.items() if not meta.get("changed_in")), key=lambda f: (tnum(f), f))


def interaction_pairs(backlog: Path) -> list[tuple[str, str]]:
    """(earlier, later) for every declared interaction, from the later ticket's interacts list."""
    pairs = {(a, t) for t, meta in feature_map(backlog).items() if TICKET.match(t)
             for a in meta.get("interacts") or []}
    return sorted(pairs, key=lambda p: (tnum(p[1]), tnum(p[0])))


def rule_ids(ticket_text: str) -> list[str]:
    return [m.group(1) for line in ticket_text.splitlines() if (m := RULE_LINE.match(line))]


def ticket_rules(backlog: Path) -> dict[str, list[str]]:
    return {t: rule_ids((backlog / "tickets" / f"{t}.md").read_text()) for t in ticket_ids(backlog)}


def suites(backlog: Path) -> list[str]:
    """seed, T01, .., Tnn: suite k holds the tests valid once T01 .. Tk are done."""
    return [SEED_SUITE, *ticket_ids(backlog)]


def final_suite(backlog: Path) -> str:
    return suites(backlog)[-1]


def features_upto(backlog: Path, suite: str) -> list[str]:
    """The features that exist in suite's state: every seed feature plus T01 .. Tk."""
    k = 0 if suite == SEED_SUITE else tnum(suite)
    return seed_features(backlog) + [t for t in ticket_ids(backlog) if tnum(t) <= k]


def grader(backlog: Path) -> Path:
    """The backlog's own grade.py, else the backlog set's, else the build set's shared one."""
    return next((p for p in (backlog / "grade.py", backlog.parent / "grade.py") if p.is_file()), SHARED_GRADER)


def stage_agent_repo(backlog: Path, dest: Path) -> Path:
    """repo/, plus BACKLOG.md and tickets/; never hidden/, reference/ or features.toml."""
    ignore = shutil.ignore_patterns("__pycache__", ".pytest_cache")
    shutil.copytree(backlog / "repo", dest, ignore=ignore)
    shutil.copytree(backlog / "tickets", dest / "tickets", ignore=ignore)
    shutil.copyfile(backlog / "BACKLOG.md", dest / "BACKLOG.md")
    return dest


def stage_suite_spec(backlog: Path, suite: str, features: list[str], dest: Path) -> Path:
    """A spec dir for grade.py: hidden/'s top-level files plus hidden/<suite>, and a features.toml
    that lists only the given features (so claims and scores cover only those)."""
    hidden = dest / "hidden"
    hidden.mkdir(parents=True)
    for entry in (backlog / "hidden").iterdir():
        if entry.is_file():
            shutil.copyfile(entry, hidden / entry.name)
    shutil.copytree(backlog / "hidden" / suite, hidden / suite,
                    ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    feats = feature_map(backlog)
    lines = [f"spec = {json.dumps(f'{backlog.name}-{suite}')}", ""]
    for fid in features:
        lines += [f"[features.{json.dumps(fid)}]", f"title = {json.dumps(str(feats.get(fid, {}).get('title', fid)))}", ""]
    (dest / "features.toml").write_text("\n".join(lines))
    return dest
