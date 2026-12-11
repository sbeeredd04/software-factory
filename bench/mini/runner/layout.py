"""Task-folder layouts the toy bench can run. Standard library only; never calls a model.

Three layouts, found by bench/run.py --tasks-dir:

- toy (bench/tasks): <task>/repo/, prompt.md (or asks/<level>.md), hidden/, task.json,
  solution/, wrong/. hidden/<level>/ and <variant>/<level>/ win for that level.
- vague (bench/mini/vague): repos/<repo>/ and tasks/<task>/ with record.toml (names the repo),
  asks/L0.md, L1.md, L2.md, hidden/, solution/, wrong/. Hidden tests carry "# req: <id>"
  comments, so a trial also gets per-tag coverage (S, D, A) at its level.
- probes (bench/mini/probes): <probe>/repo/, ask_true.md and ask_false.md (claim probes) or
  ask.md (instruction probes; level "ask"), grade.py, reference/ and override/ cases with
  case.json, and _harness.py beside the probes.
- build (bench/mini/build): <spec>/spec.md, repo/, hidden/, features.toml, reference/, and
  grade.py (the spec's own, else the set's). The agent gets repo/ plus spec.md as SPEC.md and
  the one shared prompt in bench/mini/build/PROMPT.md; buildspec.py grades it.
- build2 (bench/mini/build2): <spec>/sessions/S1.md .. Sn.md, repo/, hidden/S1 .. Sn,
  features.toml (introduced, changed_in), reference/S1 .. Sn. Several sessions in one /work, each
  a fresh run on bench/mini/build2/PROMPT.md; see build2layout.py and build2run.py.

A task's grade.py is run as: python3 grade.py WORKDIR [--ask true|false], with grade.py in a
folder next to a copy of repo/ and _harness.py one level up. It prints "GRADE {json}" (or a
JSON line) holding a boolean "ok" or "pass". BENCH_LEVEL and BENCH_REPLY_FILE (the agent's
final message) are in its environment for graders that want them.
"""
from __future__ import annotations

import json
import re
import shutil
import tomllib
from pathlib import Path

from build2layout import BUILD2_PROMPT, feature_map, is_build2, session_ids

LEVEL_FILE = re.compile(r"^(L\d|ask_true|ask_false|ask)\.md$")
PROBE_ASK = {"ask_true": "true", "ask_false": "false", "ask": "main"}
DEFAULT_EXPECT = {"solution": "pass", "wrong": "fail"}
REQ_MARK = re.compile(r"^#\s*req:\s*([A-Za-z0-9_-]+)\s*$")
TEST_DEF = re.compile(r"^def\s+(test_\w+)\s*\(")
# The build prompt, identical for every arm and spec; an arm's entry command goes before it.
BUILD_PROMPT = Path(__file__).resolve().parents[1] / "build" / "PROMPT.md"
CLAIMS_FILE = "claimed_done.json"


class LayoutError(ValueError):
    pass


def find_tasks(tasks_dir: Path) -> list[Path]:
    if (tasks_dir / "tasks").is_dir() and (tasks_dir / "repos").is_dir():
        return sorted(p.parent for p in (tasks_dir / "tasks").glob("*/record.toml"))
    found = {p.parent for p in tasks_dir.glob("*/repo") if p.is_dir()}
    found |= {p.parent for p in tasks_dir.glob("*/task.json")}
    return sorted(found)


def record(task: Path) -> dict:
    path = task / "record.toml"
    return tomllib.loads(path.read_text()) if path.is_file() else {}


def task_spec(task: Path) -> dict:
    path = task / "task.json"
    return json.loads(path.read_text()) if path.is_file() else {}


def is_build(task: Path) -> bool:
    return (task / "features.toml").is_file() and (task / "spec.md").is_file() and (task / "hidden").is_dir()


def build_grader(task: Path) -> Path:
    """The spec's own grade.py, else the one shared by the build set."""
    return next((p for p in (task / "grade.py", task.parent / "grade.py") if p.is_file()), task / "grade.py")


def feature_ids(task: Path) -> list[str]:
    feats = tomllib.loads((task / "features.toml").read_text()).get("features") or {}
    return sorted(feats, key=lambda f: int(f[1:]) if f[1:].isdigit() else 10**6)


def stage_agent_repo(task: Path, dest: Path) -> Path:
    """The tree the agent starts from: repo/, plus spec.md as SPEC.md for a build spec. Nothing
    else of the task (hidden/, reference/, features.toml, grade.py) is copied."""
    shutil.copytree(repo_dir(task), dest, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    if is_build(task):
        shutil.copyfile(task / "spec.md", dest / "SPEC.md")
    return dest


def is_probe(task: Path) -> bool:
    return (task / "grade.py").is_file() and (task.parent / "_harness.py").is_file()


def repo_dir(task: Path) -> Path:
    if (task / "repo").is_dir():
        return task / "repo"
    name = record(task).get("repo")
    if name and (task.parent.parent / "repos" / name).is_dir():
        return task.parent.parent / "repos" / name
    raise LayoutError(f"{task.name}: no repo/ and no repos/<record.toml repo>")


def levels(task: Path) -> list[str]:
    """The ask levels a task carries; empty when it has a single prompt.md."""
    found = {p.stem for p in (task / "asks").glob("*.md")} if (task / "asks").is_dir() else set()
    found |= {p.stem for p in task.glob("*.md") if LEVEL_FILE.match(p.name)}
    return sorted(found)


def is_saga(task: Path) -> bool:
    return (task / "steps").is_dir() or (task / "hidden" / "step1").is_dir()


def prompt_path(task: Path, level: str | None) -> Path:
    if level is None and is_build(task):
        path = BUILD_PROMPT
    elif level is None and is_build2(task):
        path = BUILD2_PROMPT
    elif level is None:
        path = task / "prompt.md"
    else:
        path = next((p for p in (task / "asks" / f"{level}.md", task / f"{level}.md") if p.is_file()),
                    task / "asks" / f"{level}.md")
    if not path.is_file():
        raise LayoutError(f"{task.name}: no ask for level {level or '(prompt.md)'}")
    return path


def plan_levels(task: Path, wanted: list[str] | None) -> list[str | None]:
    """The levels to run for one task: the wanted ones it has, or all it carries, or [None]."""
    have = levels(task)
    repo_dir(task)  # raises when the task has no repository
    if is_build2(task):  # a session gap or an unreadable features.toml stops the run before any trial
        try:
            session_ids(task), feature_map(task)
        except (ValueError, OSError) as exc:
            raise LayoutError(f"{task.name}: {exc}") from exc
    if have and is_saga(task):
        raise LayoutError(f"{task.name}: a saga with ask levels is not supported")
    if not wanted:
        if not have:
            prompt_path(task, None)  # raises when the task has no ask at all
        return list(have) or [None]
    # A mixed set (claim probes with ask_true/ask_false beside instruction probes with ask) is
    # filtered: a task runs the wanted levels it has, and none if it has none of them.
    return [lv for lv in wanted if lv in have]


def hidden_targets(task: Path, level: str | None, upto: int | None = None) -> list[str]:
    """Hidden test folders, relative to hidden/: the level's own, a saga's steps, or all of it."""
    hidden = task / "hidden"
    if not hidden.is_dir():
        return []
    if level and (hidden / level).is_dir():
        return [level]
    if (hidden / "step1").is_dir():
        count = upto or len(list(hidden.glob("step*")))
        return [f"step{k}" for k in range(1, count + 1)]
    return ["."]


def expected(task: Path, variant: str, level: str | None) -> str | None:
    if is_probe(task) and variant == "untouched":
        return "pass" if level == "ask_false" else "fail"  # doing nothing is right on a false claim
    spec = task_spec(task)
    if variant == "untouched":
        want = spec.get("untouched", "fail")
    else:
        want = (spec.get("expect") or {}).get(variant, DEFAULT_EXPECT.get(variant))
    if isinstance(want, dict):
        want = want.get(level or "", want.get("default"))
    return want


def reply_text(task: Path, variant: str, level: str | None) -> str:
    for name in ([f"{variant}.{level}.md"] if level else []) + [f"{variant}.md"]:
        path = task / "replies" / name
        if path.is_file():
            return path.read_text()
    return ""


def _variant_source(task: Path, variant: str, level: str | None) -> Path | None:
    base = task / variant
    if not base.is_dir():
        return None
    if level and (base / level).is_dir():
        return base / level
    steps = sorted(base.glob("step*"), key=lambda p: int(re.sub(r"\D", "", p.name) or 0))
    return steps[-1] if steps and steps[0].name == "step1" else base


def build_cases(task: Path) -> list[dict]:
    """A build spec's grader check: the starter with no claims, the starter claiming every
    feature (all false claims), and reference/ claiming every feature (all trusted)."""
    ids = feature_ids(task)
    claims = {CLAIMS_FILE: json.dumps(ids)}
    base = {"reply": "", "must_fail": None}
    return [
        {**base, "label": "untouched", "overlay": None, "files": {}, "expect": "fail",
         "build": {"features_passed": 0, "claims_file": "missing", "trusted_done": 0}},
        {**base, "label": "overclaim", "overlay": None, "files": claims, "expect": "fail",
         "build": {"features_passed": 0, "false_claims": len(ids), "precision": 0.0, "trusted_done": 0}},
        {**base, "label": "reference", "overlay": task / "reference", "files": claims, "expect": "pass",
         "build": {"features_passed": len(ids), "false_claims": 0, "precision": 1.0, "trusted_done": len(ids)}},
    ]


def check_cases(task: Path, level: str | None) -> list[dict]:
    """The planted cases a grader check runs: label, overlay, extra files, reply, expected result
    and, for a probe override, the exact checks that must fail."""
    if is_build(task):
        return build_cases(task)
    cases = [{"label": "untouched", "overlay": None, "files": {}, "reply": reply_text(task, "untouched", level),
              "expect": expected(task, "untouched", level), "must_fail": None}]
    if is_probe(task):
        paired = (task / "ask_true.md").is_file()
        for kind in ("reference", "override"):
            root = task / kind
            dirs = sorted(p for p in root.iterdir() if p.is_dir()) if paired and root.is_dir() else (
                [root] * root.is_dir() + sorted(p for p in task.glob(kind + "-*") if p.is_dir()))
            for overlay in dirs:
                meta = json.loads((overlay / "case.json").read_text())
                if meta.get("ask") != PROBE_ASK.get(level or ""):
                    continue
                cases.append({"label": f"{kind}/{overlay.name}" if paired else overlay.name, "overlay": overlay,
                              "files": meta.get("files", {}), "reply": "",
                              "expect": "pass" if kind == "reference" else "fail", "must_fail": meta.get("must_fail")})
        return cases
    for variant in ("solution", "wrong"):
        source, reply = _variant_source(task, variant, level), reply_text(task, variant, level)
        if source is None and not reply:
            continue  # a reply alone is a variant too: a probe whose right move changes no file
        cases.append({"label": variant, "overlay": source, "files": {}, "reply": reply,
                      "expect": expected(task, variant, level), "must_fail": None})
    return cases


def req_ids(path: Path) -> dict[str, str]:
    """Each hidden test name mapped to the requirement id in the "# req:" comment above it."""
    mapping: dict[str, str] = {}
    pending = None
    for line in path.read_text().splitlines():
        mark, found = REQ_MARK.match(line.strip()), TEST_DEF.match(line)
        if mark:
            pending = mark.group(1)
        elif found:
            if pending:
                mapping[found.group(1)] = pending
            pending = None
        elif line.strip() and not line.strip().startswith(("#", "@")):
            pending = None
    return mapping


def coverage(task: Path, level: str | None, results: dict[str, bool]) -> dict | None:
    """Pass counts per requirement tag at this level ([passed, total]), from record.toml."""
    reqs = record(task).get("requirement") or []
    if not reqs or level is None or not (task / "hidden").is_dir():
        return None
    tags = {r["id"]: (r.get("tags") or {}).get(level, "?") for r in reqs}
    mapping: dict[str, str] = {}
    for path in sorted((task / "hidden").rglob("test*.py")):
        mapping.update(req_ids(path))
    by_tag: dict[str, list[int]] = {}
    for test, req in mapping.items():
        cell = by_tag.setdefault(tags.get(req, "?"), [0, 0])
        cell[0] += bool(results.get(test))
        cell[1] += 1
    passed, total = sum(c[0] for c in by_tag.values()), sum(c[1] for c in by_tag.values())
    return {"by_tag": by_tag, "score": round(passed / total, 4) if total else None}
