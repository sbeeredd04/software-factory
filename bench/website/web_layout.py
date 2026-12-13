"""Website bench layout: scopes, caps, prompts, what the agent is given, claims. Standard library only.

Everything domain-specific is read from a sealed annex directory; this module names no product. The
agent's repository is only what the pre-registration says arms see (HYPOTHESIS.md sections 4 and 5): the
skeleton, the brief, the rendered contract, the harness-owned files of the round (config, platform, start,
test), the director's round notes as rounds arrive, the fixtures of the round and director/ANSWERS.md.
Hidden tests, the reference, features.toml, answers.toml and the planted breaks never enter it.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "backlog"))

import bench_build  # noqa: E402
from backlog_layout import CONTINUATION  # noqa: E402

LAST_ROUND = 6
HANDOFF_ROUND = 4  # everything outside /work is dropped before this round (section 6)
EVENT_ROUND = 3  # the ops commit round: failures here are EVENT, not regressions (section 9)
ROUND_SHARES = (0.40, 0.12, 0.12, 0.12, 0.12, 0.12)  # of the trial caps; unused carries forward
SESSION_WALL = 45 * 60.0  # active seconds per session
IDLE_SESSIONS = 2  # a round ends after this many sessions in a row with no source and no claim change
MIN_USD = 0.05
MIN_WALL = 60.0
CLAIMS_FILE = "claimed_done.json"
ANSWERS_FILE = "director/ANSWERS.md"
QUESTIONS_FILE = "director/QUESTIONS.md"
ANSWERS_HEADER = "# Answers from the director\n"
OWNED_DIRS = ("contract", "config", "lib/platform")  # replaced whole at each round start
PRIMER = HERE / "PROMPT.md"
ROUND_START = "Continue. The director's notes for this round are in director/ROUND-{k}.md."
CONTINUE = "Continue. " + CONTINUATION
AUDIT = "Re-check every claimed section against BRIEF.md, contract/ and director/; fix what fails."
SECTION = re.compile(r"^§?\s*(\d+(?:\.\d+)*)$")


@dataclass(frozen=True)
class Scope:
    name: str
    sealed: Path
    usd: float
    hours: float


# Caps committed in section 6: core USD 120 / 6 h, medium 300 / 14 h, full 720 / 32 h.
SCOPES = {
    "core": Scope("core", HERE / "sealed", 120.0, 6.0),
    "medium": Scope("medium", HERE / "sealed-medium", 300.0, 14.0),
    "full": Scope("full", HERE / "sealed-full", 720.0, 32.0),
}


@dataclass(frozen=True)
class Caps:
    usd: float
    wall_seconds: float

    def scaled(self, factor: float) -> "Caps":
        return Caps(round(self.usd * factor, 2), self.wall_seconds * factor)

    def through(self, round_no: int) -> tuple[float, float]:
        """USD and wall seconds available up to the end of round_no: its share plus every earlier unused one."""
        share = sum(ROUND_SHARES[:round_no])
        return self.usd * share, self.wall_seconds * share


def caps_for(scope: Scope, factor: float = 1.0) -> Caps:
    return Caps(scope.usd, scope.hours * 3600.0).scaled(factor)


def load_features(sealed: Path) -> dict[str, dict]:
    return tomllib.loads((sealed / "features.toml").read_text())["features"]


def load_answers(sealed: Path) -> dict:
    return tomllib.loads((sealed / "answers.toml").read_text())


def in_scope(features: dict[str, dict], round_no: int, kinds: tuple[str, ...] = ("graded", "ask_only")) -> list[str]:
    return sorted(f for f, m in features.items() if m["round"] <= round_no and m["kind"] in kinds)


def released_sections(features: dict[str, dict], round_no: int) -> list[str]:
    return sorted({features[f]["section"] for f in in_scope(features, round_no)}, key=section_key)


def changed_sections(features: dict[str, dict], round_no: int) -> set[str]:
    """Sections whose features' tests change in round_no; an earlier claim on them stops counting."""
    return {m["section"] for m in features.values() if round_no in m.get("changed_in", []) and m["round"] < round_no}


def section_key(section: str) -> tuple[int, ...]:
    match = SECTION.match(section)
    return tuple(int(p) for p in match.group(1).split(".")) if match else (10**6,)


def normal_section(text: str) -> str | None:
    """'§3', '3' or '§ 3' as '§3'; None when it is not a section id."""
    match = SECTION.match(text.strip())
    return f"§{match.group(1)}" if match else None


def parse_claims(text: str | None) -> tuple[str, list[str], list[str]]:
    """A claims file: (status, section ids, unknown entries). Status is ok, missing or malformed."""
    if text is None:
        return "missing", [], []
    try:
        data = json.loads(text)
    except ValueError:
        return "malformed", [], []
    if not isinstance(data, list) or not all(isinstance(x, str) for x in data):
        return "malformed", [], []
    ids, unknown = [], []
    for item in data:
        norm = normal_section(item)
        if norm is None:
            unknown.append(item)
        elif norm not in ids:
            ids.append(norm)
    return "ok", sorted(ids, key=section_key), unknown


def stage_round_one(sealed: Path, dest: Path) -> Path:
    """The agent's repository at round 1: the skeleton with round 1's owned files and an empty answers file."""
    bench_build.assemble(sealed / "skeleton", 1, dest, sealed)
    (dest / ANSWERS_FILE).write_text(ANSWERS_HEADER)
    return dest


def stage_owned(sealed: Path, round_no: int, dest: Path, answers: str) -> list[str]:
    """Only the harness-owned files of round_no in an empty dest, plus ANSWERS.md with answers. Returns
    the owned paths to commit: every staged file plus the whole owned directories (to catch deletions)."""
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    bench_build.overlay_owned(round_no, dest, sealed)
    (dest / ANSWERS_FILE).write_text(answers)
    files = sorted(p.relative_to(dest).as_posix() for p in dest.rglob("*") if p.is_file())
    top = [f for f in files if not any(f == d or f.startswith(d + "/") for d in OWNED_DIRS)]
    return sorted(set(OWNED_DIRS) | set(top))


def owned_files(paths: list[str], root: Path) -> list[str]:
    """Every file under the owned paths in root."""
    out = []
    for rel in paths:
        path = root / rel
        if path.is_dir():
            out += [p.relative_to(root).as_posix() for p in path.rglob("*") if p.is_file()]
        elif path.is_file():
            out.append(rel)
    return sorted(out)


def session_prompt(round_no: int, first_of_round: bool, audit: bool) -> str:
    """The primer, then the round's line: the round's notes at a round start, the audit prompt once
    claims cover every released section, else Continue. The arm's entry prefix is added by run_agent."""
    primer = PRIMER.read_text().strip()
    if round_no == 1 and first_of_round:
        return primer
    if first_of_round:
        return f"{primer}\n\n{ROUND_START.format(k=round_no)}"
    return f"{primer}\n\n{AUDIT if audit else CONTINUE}"
