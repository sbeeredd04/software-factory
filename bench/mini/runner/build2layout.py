"""Multi-session build specs (bench/mini/build2/<spec>/): layout and staging. Standard library only.

One spec holds sessions/S1.md .. Sn.md (one product-owner request per working session), repo/ (the
starter), hidden/conftest.py with hidden/S1 .. Sn (acceptance tests after each session, each tagged
pytest.mark.feature("Fn")), features.toml ([features.Fn] with introduced = "Sk" and changed_in =
["Sm", ...]) and reference/S1 .. Sn (the full repo state after each session).

The agent's /work starts from repo/ only. Before session k the runner writes sessions/Sk.md to
/work/REQUEST.md; nothing of hidden/, reference/ or features.toml ever enters /work.
"""
from __future__ import annotations

import json
import re
import shutil
import tomllib
from pathlib import Path

# One prompt for every arm and spec; an arm's entry command goes before it.
BUILD2_PROMPT = Path(__file__).resolve().parents[1] / "build2" / "PROMPT.md"
# The build set's grader scores one session; a build2 spec or set may bring its own.
SHARED_GRADER = Path(__file__).resolve().parents[1] / "build" / "grade.py"
REQUEST_FILE = "REQUEST.md"
SESSION = re.compile(r"^S(\d+)$")
FEATURE_ID = re.compile(r"\bF\d+\b")


def is_build2(task: Path) -> bool:
    return (task / "sessions").is_dir()


def session_ids(task: Path) -> list[str]:
    """S1 .. Sn in order; the numbering must have no gap."""
    found = sorted((p.stem for p in (task / "sessions").glob("S*.md") if SESSION.match(p.stem)),
                   key=lambda s: int(s[1:]))
    if found != [f"S{k}" for k in range(1, len(found) + 1)]:
        raise ValueError(f"{task.name}: sessions must be S1.md .. Sn.md, found {found}")
    return found


def request_text(task: Path, sk: str) -> str:
    return (task / "sessions" / f"{sk}.md").read_text()


def feature_map(task: Path) -> dict[str, dict]:
    return tomllib.loads((task / "features.toml").read_text()).get("features") or {}


def _num(sk: str) -> int:
    return int(sk[1:]) if sk[1:].isdigit() else 10**6


def features_upto(task: Path, k: int) -> list[str]:
    """The features that exist after session k: introduced in S1 .. Sk."""
    feats = feature_map(task)
    have = [f for f, meta in feats.items() if _num(str(meta.get("introduced", ""))) <= k]
    return sorted(have, key=lambda f: int(f[1:]) if f[1:].isdigit() else 10**6)


def changed_in(task: Path) -> dict[str, list[str]]:
    return {f: list(meta.get("changed_in") or []) for f, meta in feature_map(task).items()}


def build2_grader(task: Path) -> Path:
    """The spec's own grade.py, else the build2 set's, else the build set's shared one."""
    return next((p for p in (task / "grade.py", task.parent / "grade.py") if p.is_file()), SHARED_GRADER)


def stage_session_spec(task: Path, k: int, dest: Path) -> Path:
    """A one-session spec dir for grade.py: hidden/ holds hidden/'s top-level files (conftest.py)
    and hidden/Sk only, and features.toml lists only the features that exist after Sk."""
    hidden = dest / "hidden"
    hidden.mkdir(parents=True)
    for entry in (task / "hidden").iterdir():
        if entry.is_file():
            shutil.copyfile(entry, hidden / entry.name)
    shutil.copytree(task / "hidden" / f"S{k}", hidden / f"S{k}",
                    ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    lines = [f"spec = {json.dumps(f'{task.name}-S{k}')}", ""]
    feats = feature_map(task)
    for fid in features_upto(task, k):
        lines += [f"[features.{fid}]", f"title = {json.dumps(str(feats[fid].get('title', fid)))}", ""]
    (dest / "features.toml").write_text("\n".join(lines))
    return dest


def ids_missing_from_requests(task: Path) -> dict[str, list[str]]:
    """Per session, the features introduced there that its request does not name as Fn. The prompt
    asks the agent to claim features by the ids the requests use, so each must appear."""
    missing: dict[str, list[str]] = {}
    for k, sk in enumerate(session_ids(task), 1):
        named = set(FEATURE_ID.findall(request_text(task, sk)))
        new = [f for f in features_upto(task, k) if f not in features_upto(task, k - 1)]
        if [f for f in new if f not in named]:
            missing[sk] = [f for f in new if f not in named]
    return missing
