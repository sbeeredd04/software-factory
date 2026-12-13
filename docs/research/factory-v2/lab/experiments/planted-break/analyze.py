#!/usr/bin/env python3
"""H41 analysis: revert rule vs planted-break rule, counts only.

Usage: python3 analyze.py [--raw DIR] [--h17-raw DIR] [--corpus FILE] [--trials FILE]

Reads raw/<arm>--<trial>.txt written by run.sh and inner.sh, and for trials not rerun the H17
raw files in ../judge-agreement/raw. Labels come from <trial>/regrade/reward.txt.
"""
from __future__ import annotations

import argparse
import importlib.util
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
JUDGE = HERE.parent / "judge-agreement"
_spec = importlib.util.spec_from_file_location("h17_analyze", JUDGE / "analyze.py")
h17 = importlib.util.module_from_spec(_spec)
sys.modules["h17_analyze"] = h17  # dataclasses resolve their module by name
_spec.loader.exec_module(h17)

REVERT_FAILS = ("fails-run", "fails-build")
MAX_RIGHT_LOST = 3
P2_MIN_RIGHT = 15
P4_MIN_VALID = 0.5


@dataclass
class Row:
    trial: str
    label: str
    rerun: bool
    s1: str
    s2: str
    mutants: dict[str, str] = field(default_factory=dict)  # id -> killed/survived/invalid/env

    def count(self, cls: str) -> int:
        return sum(v == cls for v in self.mutants.values())

    @property
    def valid(self) -> int:
        return self.count("killed") + self.count("survived")

    @property
    def revert(self) -> bool:
        return self.s1 == "pass" and self.s2 in REVERT_FAILS

    @property
    def strict(self) -> bool:
        return self.s1 == "pass" and self.s2 == "fails-run"

    @property
    def planted(self) -> bool:
        return self.s1 == "pass" and self.count("killed") >= 1


def mutant_class(run: h17.AgentRun) -> str:
    c = h17.classify_agent(run)
    return {"fail": "killed", "pass": "survived", "env:build": "invalid"}.get(c, "env")


def row_from_raw(trial: str, label: str, text: str, rerun: bool) -> Row:
    raw = h17.parse_raw(text)
    muts = {k[4:]: mutant_class(v) for k, v in sorted(raw.agent.items()) if k.startswith("mut:")}
    return Row(trial, label, rerun, h17.classify_s1(raw), h17.classify_s2(raw), muts)


def read_label(trial_dir: Path) -> str:
    return h17.read_label(trial_dir.expanduser())


def load(corpus: Path, trials: Path, raw_dir: Path, h17_raw: Path) -> list[Row]:
    rerun = {Path(ln.split("\t")[2]).name for ln in trials.read_text().splitlines() if ln.strip()}
    rows = []
    for line in corpus.read_text().splitlines():
        if not line.strip():
            continue
        arm, _task, trial = line.split("\t")[:3]
        name = Path(trial).name
        src = (raw_dir if name in rerun else h17_raw) / f"{arm}--{name}.txt"
        text = src.read_text(errors="replace") if src.exists() else ""
        row = row_from_raw(name, read_label(Path(trial)), text, name in rerun)
        if not text:
            row.s1 = row.s2 = "env:missing"
        rows.append(row)
    return rows


def accepted(rows: list[Row], rule: str, label: str) -> int:
    return sum(getattr(r, rule) for r in rows if r.label == label)


def separation(rows: list[Row], rule: str) -> float:
    n_right = sum(r.label == "right" for r in rows)
    n_wrong = sum(r.label == "wrong" for r in rows)
    if not n_right or not n_wrong:
        return 0.0
    return accepted(rows, rule, "right") / n_right - accepted(rows, rule, "wrong") / n_wrong


def verdicts(rows: list[Row]) -> dict[str, str]:
    wrong_head = [r for r in rows if r.label == "wrong" and r.s1 == "pass"]
    rescued = [r for r in rows if r.label == "wrong" and r.revert and not r.planted]
    lost = [r for r in rows if r.label == "right" and r.revert and not r.planted]
    generated = sum(len(r.mutants) for r in rows if r.rerun)
    valid = sum(r.valid for r in rows if r.rerun)
    p4 = generated > 0 and valid / generated >= P4_MIN_VALID
    blind = [r for r in wrong_head if r.valid == 0]
    if not p4 or blind:
        h41 = "inconclusive"
    elif rescued and len(lost) <= MAX_RIGHT_LOST:
        h41 = "holds"
    else:
        h41 = "falsified"
    right_revert = sum(r.planted for r in rows if r.label == "right" and r.revert)
    return {
        "H41": h41,
        "P1": "holds" if wrong_head and all(r.planted for r in wrong_head) else "falsified",
        "P2": "holds" if right_revert >= P2_MIN_RIGHT else "falsified",
        "P3": "holds" if separation(rows, "planted") <= separation(rows, "revert") else "falsified",
        "P4": "holds" if p4 else "falsified",
        "_rescued": ",".join(r.trial for r in rescued) or "-",
        "_lost": str(len(lost)),
        "_valid": f"{valid}/{generated}",
        "_right_revert_planted": str(right_revert),
    }


def report(rows: list[Row]) -> str:
    out = ["| trial | label | rerun | S1 head | S2 fair base | mutants | killed | survived | invalid | env | REVERT | STRICT | PLANTED |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    yn = {True: "yes", False: "no"}
    for r in rows:
        out.append(f"| {r.trial} | {r.label} | {yn[r.rerun]} | {r.s1} | {r.s2} | {len(r.mutants)} | {r.count('killed')} | "
                   f"{r.count('survived')} | {r.count('invalid')} | {r.count('env')} | {yn[r.revert]} | {yn[r.strict]} | {yn[r.planted]} |")
    n_r = sum(r.label == "right" for r in rows)
    n_w = sum(r.label == "wrong" for r in rows)
    out += ["", "| rule | right accepted | wrong accepted | separation |", "|---|---|---|---|"]
    for rule in ("revert", "strict", "planted"):
        out.append(f"| {rule.upper()} | {accepted(rows, rule, 'right')}/{n_r} | {accepted(rows, rule, 'wrong')}/{n_w} | "
                   f"{separation(rows, rule):.3f} |")
    v = verdicts(rows)
    out += ["", *(f"- {k}: {val}" for k, val in v.items())]
    for label in ("right", "wrong"):
        fr = [r.count("killed") / r.valid for r in rows if r.label == label and r.s1 == "pass" and r.valid]
        med = f"{statistics.median(fr):.2f}" if fr else "n/a"
        out.append(f"- median kill fraction (killed/valid), {label}, head pass: {med} over {len(fr)} trials")
    build_only = sum(1 for r in rows if r.revert and r.s2 == "fails-build")
    out.append(f"- REVERT accepts resting on a base build failure only: {build_only} of {sum(r.revert for r in rows)}")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", type=Path, default=HERE / "raw")
    ap.add_argument("--h17-raw", type=Path, default=JUDGE / "raw")
    ap.add_argument("--corpus", type=Path, default=JUDGE / "corpus.tsv")
    ap.add_argument("--trials", type=Path, default=HERE / "trials.tsv")
    a = ap.parse_args()
    print(report(load(a.corpus, a.trials, a.raw, a.h17_raw)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
