"""Retrospective H99 reader selection. Python 3.11+, standard library only.

    python3 -B docs/paper/research/adoption.py
    python3 -B docs/paper/research/adoption.py --check EXPERIMENTS
    python3 -B docs/paper/research/adoption.py --extract EXPERIMENTS

The first command uses anonymous adoption.json. The second verifies it
against the saved rows. The last prints those anonymous inputs. No model
or grader runs. H83 supplies only the project of each H99 (task, rule).

H99 registered comparisons of reader model and effort. It scored whether
a blinded judge marked a decision "wanted" on 82 lists. The following rule
for changing settings was devised afterwards. For each training set, choose
the most wanted points in total. Break ties in H99's LOOKS order, so the
shipped setting wins any tie it is in. Test separately on every other
project. The original list is a reference, never a candidate.

The 123 points recur across splits. Accuracy weights points equally. Project
wins count whole held-out project scores. The folds overlap and provide no
new independent observations. The hindsight maximum uses the test labels
and is unattainable as a selection rule without further information. This
measures judged lists on reused synthetic projects, not code, time, or the
impact of changing a deployed harness.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from itertools import combinations
from math import comb
from pathlib import Path

LOOKS = ["opus-high", "opus-medium", "sonnet-high", "sonnet-medium"]
DEFAULT = 0
SCORES = ("wanted", "other", "silent")


def require(ok: bool, why: str) -> None:
    if not ok:
        raise ValueError(why)


def read(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError("could not read valid JSON") from error


def indexed(rows: list) -> dict:
    require(isinstance(rows, list) and len(rows) == 123, "expected 123 points")
    by_point = {}
    for row in rows:
        require(isinstance(row, dict) and all(isinstance(row.get(k), str) and row[k] for k in ("task", "rule")),
                "missing task or rule")
        key = row["task"], row["rule"]
        require(key not in by_point, "duplicate point")
        by_point[key] = row
    return by_point


def extract(experiments: Path) -> dict:
    folder = experiments / "stand-in"
    earlier = indexed(read(folder / "h83-rows.json"))
    judged = indexed(read(folder / "h99-rows.json"))
    require(earlier.keys() == judged.keys(), "the two studies have different points")
    projects = defaultdict(list)
    owners = {}
    for key, row in judged.items():
        project = earlier[key].get("repo")
        require(isinstance(project, str) and project, "missing project")
        require(owners.setdefault(key[0], project) == project, "a request spans projects")
        require(all(row.get(k) in SCORES for k in ("own", *LOOKS)), "missing or unknown judgement")
        projects[project].append(row)

    # No project identifiers, request text, or individual decisions leave this step.
    counts = []
    for rows in projects.values():
        counts.append({
            "requests": len({r["task"] for r in rows}),
            "points": len(rows),
            "own": sum(r["own"] == "wanted" for r in rows),
            "wanted": [sum(r[k] == "wanted" for r in rows) for k in LOOKS],
            "lost_from_own": [sum(r["own"] == "wanted" and r[k] != "wanted" for r in rows) for k in LOOKS],
            "lost_from_default": [
                sum(r[LOOKS[DEFAULT]] == "wanted" and r[k] != "wanted" for r in rows) for k in LOOKS
            ],
        })
    counts.sort(key=lambda r: (r["points"], r["wanted"], r["own"]))
    return {"schema": 1, "settings": LOOKS, "projects": counts}


def validate(data: dict) -> None:
    require(isinstance(data, dict) and data["schema"] == 1 and data["settings"] == LOOKS, "unexpected study")
    rows = data["projects"]
    require(isinstance(rows, list) and len(rows) == 12, "expected 12 projects")
    for r in rows:
        require(all(type(r[k]) is int for k in ("points", "requests", "own"))
                and 1 <= r["requests"] <= r["points"] and 0 <= r["own"] <= r["points"], "invalid project counts")
        for key in ("wanted", "lost_from_own", "lost_from_default"):
            require(isinstance(r[key], list) and len(r[key]) == len(LOOKS)
                    and all(type(n) is int and 0 <= n <= r["points"] for n in r[key]), "invalid reader counts")
        require(r["lost_from_default"][DEFAULT] == 0, "default disagrees with itself")
        for key, base in (("lost_from_own", r["own"]), ("lost_from_default", r["wanted"][DEFAULT])):
            for total, lost in zip(r["wanted"], r[key]):
                require(lost <= base and 0 <= total - (base - lost) <= r["points"] - base,
                        "impossible number of changes")
    # Cross-check the denominators, scores and spoiled picks in the H99 results.
    require([sum(r[k] for r in rows) for k in ("requests", "points", "own")] == [82, 123, 73],
            "inconsistent H99 denominators or original score")
    for key, expected in (("wanted", [83, 80, 76, 76]), ("lost_from_own", [3, 1, 3, 2])):
        require([sum(r[key][i] for r in rows) for i in range(4)] == expected, "inconsistent H99 reader score")


def splits(rows: list[dict], k: int) -> dict:
    """One fold is a set of k training projects and one separate test project."""
    indices = range(len(rows))
    settings = range(len(LOOKS))
    picks, outcomes = Counter(), Counter()
    points = selected = fixed = lost = 0
    for train in combinations(indices, k):
        choice = max(settings, key=lambda i: sum(rows[j]["wanted"][i] for j in train))
        for j, test in enumerate(rows):
            if j in train:
                continue
            picks[LOOKS[choice]] += 1
            a, b = test["wanted"][choice], test["wanted"][DEFAULT]
            outcomes["wins" if a > b else "losses" if a < b else "ties"] += 1
            points += test["points"]
            selected += a
            fixed += b
            lost += test["lost_from_default"][choice]
    repeats = comb(len(rows) - 1, k)
    require(sum(picks.values()) == 12 * repeats and points == 123 * repeats and fixed == 83 * repeats,
            "incomplete split enumeration")
    return {
        "train_projects": k, "folds": sum(picks.values()), "repetitions_per_point": repeats,
        "chosen": {key: picks[key] for key in LOOKS},
        "held_out_projects_vs_default": {key: outcomes[key] for key in ("wins", "ties", "losses")},
        "point_appearances": points, "selected_wanted": selected, "default_wanted": fixed,
        "gained_over_default": selected - fixed + lost, "lost_from_default": lost,
        "selected_percent": round(100 * selected / points, 3),
    }


def reversals(rows: list[dict]) -> list[dict]:
    """Each one-project switch and its worst transfer. Examples chosen after scoring."""
    examples = []
    for i, train in enumerate(rows):
        choice = max(range(len(LOOKS)), key=train["wanted"].__getitem__)
        if choice == DEFAULT:
            continue
        test = min((r for j, r in enumerate(rows) if j != i),
                   key=lambda r: r["wanted"][choice] - r["wanted"][DEFAULT])
        examples.append({
            "setting": LOOKS[choice],
            "training": [train["points"], train["wanted"][DEFAULT], train["wanted"][choice]],
            "worst_other_project": [test["points"], test["wanted"][DEFAULT], test["wanted"][choice]],
        })
    return examples


def report(data: dict) -> dict:
    rows = data["projects"]
    return {
        "schema": 1, "settings_in_tie_order": LOOKS, "points": sum(r["points"] for r in rows),
        "original_wanted": sum(r["own"] for r in rows),
        "fixed_wanted": {k: sum(r["wanted"][i] for r in rows) for i, k in enumerate(LOOKS)},
        "hindsight_best_per_project": sum(max(r["wanted"]) for r in rows),
        "example_columns": ["points", "default_wanted", "selected_wanted"],
        "one_project_switch_examples": reversals(rows),
        "splits": [splits(rows, k) for k in range(1, len(rows))],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    opts = parser.add_mutually_exclusive_group()
    opts.add_argument("--check", type=Path, metavar="EXPERIMENTS", help="verify counts against the archive")
    opts.add_argument("--extract", type=Path, metavar="EXPERIMENTS", help="print anonymous project counts")
    args = parser.parse_args()
    try:
        data = extract(args.extract) if args.extract else read(Path(__file__).with_suffix(".json"))
        validate(data)
        if args.check:
            require(data == extract(args.check), "archive and published counts differ")
        print(json.dumps(data if args.extract else report(data), indent=2, sort_keys=True))
    except (ValueError, KeyError, IndexError, TypeError) as error:
        parser.error(str(error) if isinstance(error, ValueError) else "invalid archive or aggregate structure")
