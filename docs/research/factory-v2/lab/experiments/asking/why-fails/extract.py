"""Derive per-requirement rows for the why-the-factory-fails analysis.

Reads bench result rows (bench/results/<stamp>.jsonl, gitignored) and writes one scrubbed row per
(trial, requirement) and one per (trial, question round) to rows.jsonl. No message text is kept:
rounds carry only a category from round_kind(). Usage:

    python3 extract.py <results-dir> <out.jsonl> NAME:STAMP[,STAMP...]:ARM ...
"""
from __future__ import annotations

import json
import os
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[7]
SETS = [ROOT / "bench/mini" / s / "tasks" for s in ("vague", "vague2", "vague3")]
PROCESS = re.compile(
    r"freez|example|principle|keep, reword|reword or drop|NO_REJECT|verif|intent|gate|park|kernel"
    r"|factory|seams?\b|red .{0,3} green|approve|go ahead|proceed|shall I|may I|okay to|ok to",
    re.IGNORECASE)
LEADIN = re.compile(r"^(\W*)(which|what|do you want|any of these|are these|is this)\b.{0,60}\?\W*$",
                    re.IGNORECASE)


def task_info(task: str, cache: dict = {}) -> tuple[dict, dict] | None:
    if task in cache:
        return cache[task]
    cache[task] = None
    for base in SETS:
        rec_path = base / task / "record.toml"
        if not rec_path.exists():
            continue
        rec = tomllib.loads(rec_path.read_text())
        tests: dict[str, list[str]] = {}
        current = None
        for line in (base / task / rec["hidden"]).read_text().splitlines():
            m = re.match(r"#\s*req:\s*([\w, ]+)", line)
            if m:
                current = [x.strip() for x in m.group(1).split(",") if x.strip()]
                continue
            m = re.match(r"def (test_\w+)", line)
            if m and current:
                tests[m.group(1)] = current
                current = None
        cache[task] = (rec, tests)
    return cache[task]


def requirement_rows(row: dict) -> list[dict] | None:
    """Per requirement: tag at this level, passed, answered. None when the pytest tail is unreadable."""
    info = task_info(row["task"])
    if not info:
        return None
    rec, tests = info
    tail = row.get("hidden_tail") or ""
    failed = {m.group(1) for m in re.finditer(r"(?:FAILED|ERROR) \S*::(test_\w+)", tail)}
    count = sum(int(m.group(1)) for m in re.finditer(r"(\d+) (?:failed|error)", tail))
    if ("passed" not in tail and "failed" not in tail) or len(failed) != count:
        return None
    out = []
    for req in rec["requirement"]:
        tag = req["tags"].get(row.get("level") or "L0")
        mine = [t for t, ids in tests.items() if req["id"] in ids]
        if not mine or tag == "F":
            continue
        out.append({"rid": req["id"], "tag": tag, "ok": all(t not in failed for t in mine),
                    "answered": req["id"] in (row.get("answered_ids") or [])})
    return out


def round_kind(questions: list[dict]) -> str:
    if any(q["matched"] for q in questions):
        return "product_matched"
    texts = [q["text"] for q in questions]
    if all(PROCESS.search(t) for t in texts):
        return "process"
    if any(LEADIN.match(t.strip()) for t in texts):
        return "leadin_unmatched"
    return "other_unmatched"


def main() -> None:
    results, out_path, specs = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    with out_path.open("w") as out:
        for spec in specs:
            name, stamps, arm = spec.split(":")
            for stamp in stamps.split(","):
                for line in (results / f"{stamp}.jsonl").read_text().splitlines():
                    row = json.loads(line) if line.strip() else None
                    if not row or row.get("arm") != arm or not row.get("valid"):
                        continue
                    reqs = requirement_rows(row)
                    rounds: dict[int, list[dict]] = {}
                    for q in row.get("questions") or []:
                        rounds.setdefault(q["round"], []).append(q)
                    out.write(json.dumps({
                        "group": name, "stamp": stamp, "arm": arm, "task": row["task"],
                        "level": row["level"], "trial": row["trial"],
                        "task_pass": bool(row.get("task_pass")), "requirements": reqs,
                        "rounds": [{"round": n, "kind": round_kind(qs), "questions": len(qs),
                                    "matched": sorted({i for q in qs for i in q["matched"]})}
                                   for n, qs in sorted(rounds.items())],
                        "diff_added": row.get("diff_added")}) + "\n")


if __name__ == "__main__":
    main()
