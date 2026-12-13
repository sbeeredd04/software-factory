#!/usr/bin/env python3
"""Check that a backlog grades as designed, on this machine, with no model and no Docker.

    python3 bench/backlog/backlog_validate.py bench/backlog/B1 [--no-grade]

Checks: the layout (tickets T01 .. Tnn, features.toml kinds and the fixed mix for 16 tickets,
changed_in and interacts pointing the right way, the precedence sentence in BACKLOG.md, one suite
and one reference per ticket), the seed's size and visible suite, the lints L1, L2 and cross
coverage (backlog_lint.py), and with grading: the seed passes hidden/seed, reference/Tk passes
hidden/Tk, and reference/T(k-1) (the seed for T01) fails Tk in hidden/Tk (fails-before, so no
ticket's acceptance tests are vacuous). Prints one JSON object; exit 1 on any failed check.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from backlog_grade import FAULTS, checkpoint_fields, copy_fill, grade_in_box  # noqa: E402
from backlog_layout import (  # noqa: E402
    KINDS, MIX, PRECEDENCE, SEED_SUITE, TICKET, feature_map, features_upto, seed_features, ticket_ids, tnum,
)
from backlog_lint import cross_coverage, lint_l1, lint_l2  # noqa: E402
from grading import LocalBox  # noqa: E402

SEED_LINES = (8000, 12000)
SEED_MODULES = 40
VISIBLE_SECONDS = 60


def layout_problems(backlog: Path) -> list[str]:
    tickets, feats, problems = ticket_ids(backlog), feature_map(backlog), []
    kinds = {t: feats.get(t, {}).get("kind") for t in tickets}
    problems += [f"{t}: not in features.toml" for t in tickets if t not in feats]
    problems += [f"{t}: kind {k!r} not in {KINDS}" for t, k in kinds.items() if t in feats and k not in KINDS]
    problems += [f"{f}: neither a ticket nor seed = true" for f, m in feats.items() if not TICKET.match(f) and not m.get("seed")]
    if len(tickets) == 16 and {k: sum(1 for v in kinds.values() if v == k) for k in MIX} != MIX:
        problems.append(f"ticket mix is not {MIX}")
    for f, meta in feats.items():
        problems += [f"{f}: changed_in {c} is not a later ticket" for c in meta.get("changed_in") or []
                     if c not in tickets or (f in tickets and tnum(c) <= tnum(f))]
        problems += [f"{f}: interacts {a} is not an earlier ticket" for a in meta.get("interacts") or []
                     if a not in tickets or tnum(a) >= tnum(f)]
    if PRECEDENCE not in " ".join((backlog / "BACKLOG.md").read_text().split()):
        problems.append("BACKLOG.md does not state the precedence rule")
    for suite in (SEED_SUITE, *tickets):
        if not (backlog / "hidden" / suite).is_dir():
            problems.append(f"hidden/{suite} missing")
    problems += [f"reference/{t} missing" for t in tickets if not (backlog / "reference" / t).is_dir()]
    return problems


def seed_size(backlog: Path) -> dict:
    repo = backlog / "repo"
    code = [p for p in repo.rglob("*.py") if "tests" not in p.relative_to(repo).parts
            and not p.name.startswith("test_")]
    lines = sum(len(p.read_text(errors="replace").splitlines()) for p in code)
    return {"code_lines": lines, "modules": len(code), "data_dir": (repo / "data").is_dir(),
            "size_ok": SEED_LINES[0] <= lines <= SEED_LINES[1] and len(code) >= SEED_MODULES}


def visible_suite(backlog: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="backlog-visible-") as tmp:
        tree = Path(tmp) / "repo"
        shutil.copytree(backlog / "repo", tree)
        started = time.monotonic()
        proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=tree,
                              capture_output=True, text=True, timeout=600, check=False)
        seconds = round(time.monotonic() - started, 1)
    return {"visible_pass": proc.returncode == 0, "visible_seconds": seconds,
            "visible_tail": proc.stdout.strip().splitlines()[-1:] if proc.stdout.strip() else [],
            "visible_ok": proc.returncode == 0 and seconds < VISIBLE_SECONDS}


def _grade_tree(box: LocalBox, backlog: Path, tree: Path, suite: str, feats: list[str]) -> dict:
    box.reset(["/check"])
    box.put(tree, "/check/tree")
    try:
        return checkpoint_fields(grade_in_box(box, backlog, copy_fill(box, "/check/tree"), suite, feats))
    except FAULTS as exc:
        return {"grader_error": str(exc), "passing_ids": []}
    finally:
        box.reset(["/check"])


def grade_checks(backlog: Path, box: LocalBox) -> dict:
    """seed passes hidden/seed; reference/Tk passes hidden/Tk; reference/T(k-1) fails Tk."""
    seed = _grade_tree(box, backlog, backlog / "repo", SEED_SUITE, seed_features(backlog))
    out = {"seed_ok": "grader_error" not in seed and set(seed["passing_ids"]) == set(seed_features(backlog)),
           "tickets": []}
    prev = backlog / "repo"
    for tid in ticket_ids(backlog):
        feats = features_upto(backlog, tid)
        ref = _grade_tree(box, backlog, backlog / "reference" / tid, tid, feats)
        before = _grade_tree(box, backlog, prev, tid, [tid])
        entry = {"ticket": tid, "reference_failing": sorted(set(feats) - set(ref["passing_ids"])),
                 "reference_ok": "grader_error" not in ref and set(ref["passing_ids"]) == set(feats),
                 "fails_before_ok": "grader_error" not in before and tid not in before["passing_ids"]}
        errors = [g["grader_error"] for g in (ref, before) if "grader_error" in g]
        if errors:
            entry["grader_error"] = errors[0]
        out["tickets"].append(entry)
        prev = backlog / "reference" / tid
    out["references_ok"] = all(t["reference_ok"] for t in out["tickets"])
    out["fails_before_ok"] = all(t["fails_before_ok"] for t in out["tickets"])
    return out


def validate(backlog: Path, grade: bool = True, box: LocalBox | None = None) -> dict:
    row: dict = {"backlog": backlog.name}
    try:
        row["layout_problems"] = layout_problems(backlog)
    except (OSError, ValueError) as exc:
        return {**row, "layout_problems": [str(exc)], "ok": False}
    row["L1"], row["L2"], row["cross"] = lint_l1(backlog), lint_l2(backlog), cross_coverage(backlog)
    row["seed"] = seed_size(backlog)
    checks = [not row["layout_problems"], not row["L1"], not row["L2"], not row["cross"], row["seed"]["size_ok"]]
    if grade and not row["layout_problems"]:
        row["seed"].update(visible_suite(backlog))
        with tempfile.TemporaryDirectory(prefix="backlog-validate-") as tmp:
            row["grading"] = grade_checks(backlog, box or LocalBox(Path(tmp)))
        g = row["grading"]
        checks += [row["seed"]["visible_ok"], g["seed_ok"], g["references_ok"], g["fails_before_ok"]]
    row["ok"] = all(checks)
    return row


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("backlog", type=Path)
    ap.add_argument("--no-grade", action="store_true", help="layout, size and lints only")
    opts = ap.parse_args(argv)
    row = validate(opts.backlog.resolve(), grade=not opts.no_grade)
    print(json.dumps(row, indent=2, sort_keys=True))
    return 0 if row["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
