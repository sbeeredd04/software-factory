"""Assemble graded build directories for the website bench (no model calls, stdlib only).

A build is a base tree (an arm's checkout, the skeleton or the reference) with the canonical harness-owned
files of one round laid over it. Everything domain-specific is read from the sealed annex directory.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEALED = HERE / "sealed"
ROUNDS = range(1, 7)

_SINCE = re.compile(r"<!-- since (\d+) -->(.*?)<!-- end -->", re.S)
_UNTIL = re.compile(r"<!-- until (\d+) -->(.*?)<!-- end -->", re.S)


def render(text: str, round_no: int, variables: dict[str, list[list]]) -> str:
    """Resolve round markers and {{name}} variables for one round."""
    text = _SINCE.sub(lambda m: m.group(2) if round_no >= int(m.group(1)) else "", text)
    text = _UNTIL.sub(lambda m: m.group(2) if round_no <= int(m.group(1)) else "", text)
    for name, steps in variables.items():
        value = [v for start, v in steps if round_no >= start][-1]
        text = text.replace("{{" + name + "}}", value)
    return text


def render_contract(round_no: int, dest: Path, sealed: Path = SEALED) -> None:
    src = sealed / "contract-src"
    variables = json.loads((src / "_vars.json").read_text())
    dest.mkdir(parents=True, exist_ok=True)
    for path in sorted(src.glob("*.md")):
        body = render(path.read_text(), round_no, variables)
        if body.strip():
            (dest / path.name).write_text(body)


def overlay_owned(round_no: int, dest: Path, sealed: Path = SEALED) -> None:
    """Lay the canonical owned files of round_no over dest (replacing whatever is there)."""
    owned = sealed / "owned"
    plan = json.loads((owned / "overlay.json").read_text())
    for sub in ("contract", "config", "lib/platform"):
        shutil.rmtree(dest / sub, ignore_errors=True)
    render_contract(round_no, dest / "contract", sealed)
    shutil.copytree(owned / "config", dest / "config")
    platform = dest / "lib" / "platform"
    platform.mkdir(parents=True)
    version = [v for start, v in plan["platform_versions"] if round_no >= start][-1]
    for part in ("common", version):
        for path in (owned / "platform" / part).glob("*.js"):
            shutil.copy2(path, platform / path.name)
    for name in ("start", "test"):
        shutil.copy2(owned / name, dest / name)
        (dest / name).chmod(0o755)
    shutil.copy2(sealed / "BRIEF.md", dest / "BRIEF.md")
    director = dest / "director"
    director.mkdir(exist_ok=True)
    for k in range(2, round_no + 1):
        shutil.copy2(sealed / "rounds" / f"ROUND-{k}.md", director / f"ROUND-{k}.md")
    for start, name in plan["fixtures"]:
        if round_no >= start:
            shutil.copy2(owned / "fixtures" / name, director / name)


def assemble(base: Path, round_no: int, dest: Path, sealed: Path = SEALED) -> Path:
    """Copy base to dest and overlay the owned files of round_no. Returns dest."""
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(base, dest, ignore=shutil.ignore_patterns("node_modules", ".git", "data"))
    overlay_owned(round_no, dest, sealed)
    return dest


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("round", type=int)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    print(assemble(args.base, args.round, args.dest))
