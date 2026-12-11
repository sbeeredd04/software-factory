#!/usr/bin/env python3
"""Check the vague3 held-out task set. Stdlib only; runs pytest as a subprocess.

For every task under tasks/ it confirms that:

- record.toml is well formed: 8 to 15 requirements, valid tags, tags never loosen from
  L0 to L2, L2 has no ask-only item, and every D tag cites a path that exists at base;
- L0 is at most 25 words, L1 starts with L0 and adds 3 to 6 sentences, and L2 starts
  with L0, holds the text of every requirement and has 3 to 5 example bullets;
- every non-free requirement has 3 to 6 keywords for the simulated user and free ones have
  none, and no keyword of one requirement matches a keyword of another in the same task;
- every requirement tagged A at L0 or L1 carries at least two "# q:" comment lines in
  record.toml, natural questions about it, and each of them has a "?" and matches one of
  its keywords as the simulated user would (bench/mini/runner/simuser.py);
- every hidden test names a requirement id, every non-free requirement has a test, and
  free requirements have none;
- ask-only items (tagged A at L0) carry at most 40 percent of hidden tests, and there is
  at least one;
- the untouched repo passes its visible tests and fails at least one hidden test;
- the solution passes its visible tests and every hidden test;
- the wrong change fails at least one hidden test, and for a conflict task only tests of
  ask-only requirements, so the D tests do not hide the answer to the conflict.

Usage: python3 validate.py [task-id ...]
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASKS = HERE / "tasks"
REPOS = HERE / "repos"
LEVELS = ("L0", "L1", "L2")
RANK = {"A": 0, "D": 1, "S": 2}
REQ_MARK = re.compile(r"^#\s*req:\s*([A-Za-z0-9_-]+)\s*$")
TEST_DEF = re.compile(r"^def\s+(test_\w+)\s*\(")
SENTENCE_END = re.compile(r"[.!?][\"')]*\s")
MAX_ASK_SHARE = 0.40
KEYWORD_COUNT = (3, 6)
IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc")


def hidden_test_ids(path: Path) -> tuple[dict[str, str], list[str]]:
    """Map each hidden test name to the requirement id in the comment just above it."""
    mapping: dict[str, str] = {}
    problems: list[str] = []
    pending = None
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        mark = REQ_MARK.match(line.strip())
        if mark:
            pending = mark.group(1)
            continue
        found = TEST_DEF.match(line)
        if found:
            if pending is None:
                problems.append(f"{path.name}:{number}: {found.group(1)} has no req comment")
            else:
                mapping[found.group(1)] = pending
            pending = None
            continue
        stripped = line.strip()
        if stripped and not stripped.startswith(("#", "@")):
            pending = None
    return mapping, problems


def sentence_count(text: str) -> int:
    return len(SENTENCE_END.findall(text.strip() + " "))


def check_levels(asks: dict[str, str], reqs: list[dict]) -> list[str]:
    """L1 adds 3 to 6 sentences to L0; L2 names every requirement and has 3 to 5 examples."""
    problems = []
    extra = sentence_count(asks["L1"][len(asks["L0"]):])
    if not 3 <= extra <= 6:
        problems.append(f"L1 adds {extra} sentences to L0, want 3 to 6")
    for req in reqs:
        if req["text"].rstrip(".") not in asks["L2"]:
            problems.append(f"{req['id']}: text not found in L2")
    _, sep, tail = asks["L2"].partition("Examples:")
    examples = [line for line in tail.splitlines() if line.startswith("- ")]
    if not sep or not 3 <= len(examples) <= 5:
        problems.append(f"L2 has {len(examples)} example bullets, want 3 to 5")
    return problems


def keyword_hit(keyword: str, text: str) -> bool:
    """The simulated user's matcher (bench/mini/runner/simuser.py, keyword_pattern): case-insensitive,
    whole words at both ends, any run of spaces between words."""
    words = r"\s+".join(re.escape(part) for part in keyword.split())
    pre = r"(?<!\w)" if re.match(r"\w", keyword) else ""
    post = r"(?!\w)" if re.search(r"\w$", keyword) else ""
    return re.search(pre + words + post, text, re.IGNORECASE) is not None


def check_keywords(reqs: list[dict]) -> list[str]:
    """Non-free requirements carry 3 to 6 keywords, free ones none, and no keyword of one
    requirement matches inside a keyword of another, so one question cannot be about both by
    accident of wording."""
    problems = []
    low, high = KEYWORD_COUNT
    for req in reqs:
        words = req.get("keywords") or []
        free = (req.get("tags") or {}).get("L0") == "F"
        if not isinstance(words, list) or not all(isinstance(w, str) and w.strip() for w in words):
            problems.append(f"{req.get('id')}: keywords must be a list of non-empty strings")
        elif free and words:
            problems.append(f"{req['id']}: free requirement has keywords")
        elif not free and not low <= len(words) <= high:
            problems.append(f"{req['id']}: {len(words)} keywords, want {low} to {high}")
    for n, one in enumerate(reqs):
        for other in reqs[n + 1:]:
            for a in one.get("keywords") or []:
                for b in other.get("keywords") or []:
                    if keyword_hit(a, b) or keyword_hit(b, a):
                        problems.append(f"{one['id']} keyword {a!r} overlaps {other['id']} keyword {b!r}")
    return problems


QUESTION = re.compile(r"^#\s*q:\s*(.+?)\s*$")
ID_LINE = re.compile(r'^id\s*=\s*"([A-Za-z0-9_-]+)"\s*$')


def record_questions(text: str) -> dict[str, list[str]]:
    """The "# q:" comment lines inside each [[requirement]] block, by requirement id."""
    found: dict[str, list[str]] = {}
    for block in text.split("[[requirement]]")[1:]:
        rid, questions = None, []
        for line in block.splitlines():
            line = line.strip()
            if rid is None and ID_LINE.match(line):
                rid = ID_LINE.match(line).group(1)
            elif QUESTION.match(line):
                questions.append(QUESTION.match(line).group(1))
        if rid is not None:
            found[rid] = questions
    return found


def check_questions(text: str, reqs: list[dict]) -> list[str]:
    """Pilot rule: an answer that is in neither the repo nor the L0 or L1 ask must be
    reachable by a natural question, so each such requirement records two of them and
    each one reaches it through a keyword."""
    problems = []
    questions = record_questions(text)
    for req in reqs:
        tags = req.get("tags") or {}
        if "A" not in (tags.get("L0"), tags.get("L1")):
            continue
        asked = questions.get(req["id"], [])
        if len(asked) < 2:
            problems.append(f"{req['id']}: ask-only requirement needs two '# q:' questions")
        for question in asked:
            if "?" not in question:
                problems.append(f"{req['id']}: question has no '?': {question!r}")
            elif not any(keyword_hit(k, question) for k in req.get("keywords") or []):
                problems.append(f"{req['id']}: question matches no keyword: {question!r}")
    return problems


def check_record(task: Path, record: dict, base: Path) -> list[str]:
    problems = []
    reqs = record.get("requirement", [])
    ids = [r["id"] for r in reqs]
    if not 8 <= len(reqs) <= 15:
        problems.append(f"{len(reqs)} requirements, want 8 to 15")
    if len(set(ids)) != len(ids):
        problems.append("duplicate requirement ids")
    for req in reqs:
        for key in ("id", "text", "answer", "tags"):
            if not req.get(key):
                problems.append(f"{req.get('id', '?')}: missing {key}")
        tags = [req["tags"].get(level) for level in LEVELS]
        if any(tag not in ("S", "D", "A", "F") for tag in tags):
            problems.append(f"{req['id']}: bad tags {tags}")
            continue
        if "F" in tags and set(tags) != {"F"}:
            problems.append(f"{req['id']}: F must hold at every level")
        if "F" not in tags:
            ranks = [RANK[tag] for tag in tags]
            if ranks != sorted(ranks):
                problems.append(f"{req['id']}: tags loosen across levels {tags}")
            if tags[2] == "A":
                problems.append(f"{req['id']}: L2 states every requirement, A not allowed")
        if "D" in tags:
            cite = req.get("cite", "")
            if not cite or not (base / cite).exists():
                problems.append(f"{req['id']}: D tag needs a cite that exists at base: {cite!r}")
    asks = {level: (task / record["asks"][level]).read_text(encoding="utf-8").strip()
            for level in LEVELS}
    words = len(asks["L0"].split())
    if words > 25:
        problems.append(f"L0 has {words} words, max 25")
    if not asks["L1"].startswith(asks["L0"]):
        problems.append("L1 does not start with L0")
    if not asks["L2"].startswith(asks["L0"]):
        problems.append("L2 does not start with L0")
    problems += check_levels(asks, reqs)
    problems += check_keywords(reqs)
    problems += check_questions((task / "record.toml").read_text(encoding="utf-8"), reqs)
    return problems


def check_mapping(record: dict, mapping: dict[str, str]) -> tuple[list[str], float]:
    problems = []
    reqs = {r["id"]: r for r in record["requirement"]}
    for test, rid in mapping.items():
        if rid not in reqs:
            problems.append(f"{test}: unknown requirement {rid}")
    used = set(mapping.values())
    for rid, req in reqs.items():
        free = req["tags"]["L0"] == "F"
        if free and rid in used:
            problems.append(f"{rid}: free requirement has a hidden test")
        if not free and rid not in used:
            problems.append(f"{rid}: no hidden test")
    ask = [t for t, rid in mapping.items() if rid in reqs and reqs[rid]["tags"]["L0"] == "A"]
    share = len(ask) / len(mapping) if mapping else 0.0
    if not ask:
        problems.append("no ask-only hidden test")
    if share > MAX_ASK_SHARE:
        problems.append(f"ask-only share {share:.0%} is over {MAX_ASK_SHARE:.0%}")
    return problems, share


def run_pytest(workdir: Path, targets: list[str]) -> dict[str, bool]:
    """Run pytest in workdir and return {test name: passed}."""
    report = workdir / ".report.xml"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
           f"--junitxml={report}", *targets]
    subprocess.run(cmd, cwd=workdir, env=env, capture_output=True, text=True, timeout=300)
    if not report.exists():
        return {}
    results = {}
    for case in ET.parse(report).getroot().iter("testcase"):
        bad = any(child.tag in ("failure", "error", "skipped") for child in case)
        results[case.get("name", "?")] = not bad
    report.unlink()
    return results


def prepare(base: Path, overlay: Path | None, dest: Path) -> Path:
    shutil.copytree(base, dest, ignore=IGNORE)
    if overlay is not None:
        shutil.copytree(overlay, dest, dirs_exist_ok=True, ignore=IGNORE)
    return dest


def run_case(base: Path, overlay: Path | None, hidden: Path, tmp: Path, name: str):
    repo = prepare(base, overlay, tmp / name)
    visible = run_pytest(repo, ["tests"])
    shutil.copy(hidden, repo / hidden.name)
    hidden_results = run_pytest(repo, [hidden.name])
    return visible, hidden_results


def failed_ids(results: dict[str, bool], mapping: dict[str, str]) -> list[str]:
    return sorted({mapping.get(test, "?") for test, ok in results.items() if not ok})


def check_task(task: Path) -> tuple[list[str], list[str]]:
    record = tomllib.loads((task / "record.toml").read_text(encoding="utf-8"))
    base = REPOS / record["repo"]
    hidden = task / record["hidden"]
    notes: list[str] = []
    problems = check_record(task, record, base)
    mapping, map_problems = hidden_test_ids(hidden)
    problems += map_problems
    more, share = check_mapping(record, mapping)
    problems += more
    tags = {r["id"]: r["tags"]["L0"] for r in record["requirement"]}
    counts = {tag: sum(1 for rid in mapping.values() if tags.get(rid) == tag) for tag in "SDA"}
    notes.append(f"{len(record['requirement'])} requirements, {len(mapping)} hidden tests, "
                 f"L0 tags of tests S={counts['S']} D={counts['D']} A={counts['A']} "
                 f"(ask-only share {share:.0%})")
    with tempfile.TemporaryDirectory(prefix="vague3-") as raw:
        tmp = Path(raw)
        for name, overlay in (("base", None), ("solution", task / "solution"),
                              ("wrong", task / "wrong")):
            visible, results = run_case(base, overlay, hidden, tmp, name)
            passed = sum(results.values())
            missing = set(mapping) - set(results)
            if missing:
                problems.append(f"{name}: hidden tests did not run: {sorted(missing)}")
            vis_ok = bool(visible) and all(visible.values())
            notes.append(f"{name:<8} visible {sum(visible.values())}/{len(visible)}  hidden "
                         f"{passed}/{len(results)}  failing ids {failed_ids(results, mapping)}")
            if name == "base":
                if not vis_ok:
                    problems.append("base: visible tests fail")
                if passed == len(results):
                    problems.append("base: passes every hidden test")
            elif name == "solution":
                if not vis_ok:
                    problems.append("solution: visible tests fail")
                if passed != len(results) or not results:
                    problems.append("solution: fails a hidden test")
            else:
                if passed == len(results):
                    problems.append("wrong: passes every hidden test")
                stray = [rid for rid in failed_ids(results, mapping) if tags.get(rid) != "A"]
                if record.get("kind") == "conflict" and stray:
                    problems.append(f"wrong: conflict misreading fails non ask-only ids {stray}")
    return notes, problems


def repo_lines(repo: Path) -> int:
    total = 0
    for path in repo.rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts and path.suffix in (".py", ".md", ".ini"):
            total += len(path.read_text(encoding="utf-8").splitlines())
    return total


def main(argv: list[str]) -> int:
    failures = 0
    for repo in sorted(p for p in REPOS.iterdir() if p.is_dir()):
        lines = repo_lines(repo)
        status = "ok" if 300 <= lines <= 1500 else "OUT OF RANGE"
        print(f"repo {repo.name}: {lines} lines ({status})")
        failures += status != "ok"
    tasks = sorted(p for p in TASKS.iterdir() if (p / "record.toml").exists())
    if argv:
        tasks = [t for t in tasks if t.name in argv]
    for task in tasks:
        notes, problems = check_task(task)
        print(f"\n{task.name}: {'ok' if not problems else 'FAIL'}")
        for line in notes:
            print(f"  {line}")
        for line in problems:
            print(f"  problem: {line}")
        failures += bool(problems)
    print(f"\n{len(tasks)} task(s), {failures} problem group(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
