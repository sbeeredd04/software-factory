"""Extract question blocks for H31 (instrument validity). Rerunnable; read-only on the repo.

Usage: python3 extract.py [--repo /path/to/sf-lab-losses] [--seed 31]
Writes blocks.jsonl (blind: id, task, text) and key.jsonl (id -> run, arm, stamp, trial, round,
current_matched) beside this script, and prints counts per run and arm.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent
# (run, arm label, stamp, task set dir)
RUNS = [
    ("h28", "factory", "20261211T120040Z", "vague"),   # raw/h28.jsonl rows = this stamp, 54/54
    ("h29", "factory", "20261211T140407Z", "vague2"),
    ("h29", "deferred", "20261211T140412Z", "vague2"),
    ("h29", "baseline", "20261211T140417Z", "vague2"),
    ("h30", "deferred-v2", "20261211T141848Z", "vague2"),
]
LEVELS = ("L0", "L1")


def load_simuser(repo: Path):
    sys.dont_write_bytecode = True  # leave the repo untouched
    sys.path.insert(0, str(repo / "bench/mini/runner"))
    import simuser  # noqa: E402
    return simuser


def blocks_of(text: str, su) -> list[dict]:
    """A "?" line (same test as simuser.message_questions) plus the non-blank lines directly
    under it, up to the next blank line, "?" line or code fence. Duplicate "?" lines in one
    message are skipped, as message_questions skips them."""
    out, seen, cur, fenced = [], set(), None, False
    for line in (text or "").splitlines():
        if su.FENCE.match(line):
            fenced = not fenced
            cur = None
            continue
        if fenced:
            continue
        is_q = "?" in su.INLINE_CODE.sub("", line)
        if is_q:
            cur = None
            q = line.strip()
            if q in seen:
                continue
            seen.add(q)
            cur = {"question": q, "lines": [line.rstrip()]}
            out.append(cur)
        elif not line.strip():
            cur = None
        elif cur is not None:
            cur["lines"].append(line.rstrip())
    assert [b["question"] for b in out] == su.message_questions(text), "block split disagrees with simuser"
    return out


def round_files(results: Path, stamp: str, arm_file: str, task: str, level: str, trial: int) -> list[Path]:
    base = f"{arm_file}-{task}-{level}-{trial}-{stamp}"
    d = results / stamp
    return [d / f"{base}.json", d / f"{base}-r1.json", d / f"{base}-r2.json"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--seed", type=int, default=31)
    args = ap.parse_args()
    repo = Path(args.repo)
    su = load_simuser(repo)
    results = repo / "bench/results"
    rows, mismatches = [], []
    for run, arm, stamp, tset in RUNS:
        for line in (results / f"{stamp}.jsonl").read_text().splitlines():
            trial = json.loads(line)
            if trial["level"] not in LEVELS:
                continue
            reqs = su.requirements(repo / "bench/mini" / tset / "tasks" / trial["task"])
            files = round_files(results, stamp, trial["arm"], trial["task"], trial["level"], trial["trial"])
            # Round k (1..MAX_ROUNDS) was answered iff the simulated user resumed: file k+1 exists.
            answered = [k for k in range(1, su.MAX_ROUNDS + 1) if files[k - 1].is_file() and files[k].is_file()]
            if len(answered) != (trial.get("rounds") or 0):
                mismatches.append((stamp, trial["task"], trial["level"], trial["trial"], answered, trial.get("rounds")))
            for k in answered:
                result = json.loads(files[k - 1].read_text()).get("result") or ""
                for b in blocks_of(result, su):
                    rows.append({
                        "run": run, "arm": arm, "stamp": stamp, "task": trial["task"], "level": trial["level"],
                        "trial": trial["trial"], "round": k,
                        "current_matched": su.matched_ids(b["question"], reqs),
                        "text": "\n".join(b["lines"]),
                    })
    random.Random(args.seed).shuffle(rows)
    with (OUT / "blocks.jsonl").open("w") as fb, (OUT / "key.jsonl").open("w") as fk:
        for i, r in enumerate(rows, 1):
            bid = f"b{i:04d}"
            fb.write(json.dumps({"id": bid, "task": r["task"], "text": r["text"]}) + "\n")
            fk.write(json.dumps({"id": bid, **{k: v for k, v in r.items() if k != "text"}}) + "\n")
    counts = Counter((r["run"], r["arm"]) for r in rows)
    trials = Counter((r["run"], r["arm"], r["task"], r["level"], r["trial"]) for r in rows)
    matched = Counter((r["run"], r["arm"]) for r in rows if r["current_matched"])
    for (run, arm), n in sorted(counts.items()):
        t = sum(1 for k in trials if k[:2] == (run, arm))
        print(f"{run}\t{arm}\tblocks={n}\ttrials_with_blocks={t}\tblocks_matched_now={matched[(run, arm)]}")
    print(f"total\tblocks={len(rows)}")
    if mismatches:
        print("answered-round mismatches vs jsonl 'rounds':", mismatches)


if __name__ == "__main__":
    main()
