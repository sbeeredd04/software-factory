"""Score how far the factory loop got in each trial of a SWE-bench Pro job.

Reads only agent output and the regrade: agent/claude-code.txt, agent/bench-meta.json and
regrade/regrade.json. Prints one JSON line per trial. Measures, per trial:

- lane: the lane the run took (`fast`, `full` or `intake` when intake ran, else none)
- freeze_step / first_edit_step: the stream index of the first successful `factory freeze` and of
  the first Write, Edit or in-place shell edit of a file outside .factory/
- lock_before_edit: a freeze came before the first code edit
- final_phase, verdicts: where the run ended and every verify outcome recorded
- example_judged: a verify verdict holds an accept-/reject- item that ran (pass or fail)
- reward: the fresh-image regrade
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

SHELL_EDIT = re.compile(r"\bsed -i|\bperl -pi|\bgit apply\b|\bpatch -p|\btee \S|>\s*[\w./-]+\.(ts|tsx|js|py|go|json)\b")
# An inline script (heredoc or -c/-e) that writes a file, e.g. python - <<'E' ... write_text(...).
SCRIPT_RUN = re.compile(r"\b(python3?|node)\b[^\n]*(<<|\s-[ce]\s)")
SCRIPT_WRITE = re.compile(r"write_text\(|\.write\(|open\([^)]*['\"][wa]\+?['\"]|writeFileSync\(")


def _events(path: Path) -> list[dict]:
    out = []
    for line in path.read_text(errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            event = None
        out.append(event if isinstance(event, dict) else {})
    return out


def _is_code_edit(name: str, args: dict) -> bool:
    if name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        return "/.factory/" not in str(args.get("file_path", ""))
    if name == "Bash":
        cmd = str(args.get("command", ""))
        edits = SHELL_EDIT.search(cmd) or (SCRIPT_RUN.search(cmd) and SCRIPT_WRITE.search(cmd))
        return bool(edits) and ".factory/" not in cmd
    return False


def stream_facts(events: list[dict]) -> dict:
    calls, results = {}, {}
    for i, ev in enumerate(events):
        message = ev.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if not isinstance(content, list):
            continue
        for part in content:
            if part.get("type") == "tool_use":
                calls[part["id"]] = (i, part.get("name"), part.get("input") or {})
            elif part.get("type") == "tool_result":
                results[part.get("tool_use_id")] = part
    lane, freeze, edit = None, None, None
    for tid, (i, name, args) in sorted(calls.items(), key=lambda kv: kv[1][0]):
        cmd = str(args.get("command", "")) if name == "Bash" else ""
        lane_hit = re.search(r"factory begin\b.*--lane[ =](\w+)", cmd)
        if lane is None and lane_hit:
            lane = lane_hit.group(1)
        if lane is None and name == "Skill" and "intake" in str(args.get("skill", "")):
            lane = "intake"
        begun = re.search(r'"lane":\s*"(\w+)"', str((results.get(tid) or {}).get("content", ""))) if "factory begin" in cmd else None
        if lane is None and begun:
            lane = begun.group(1)
        if freeze is None and re.search(r"factory freeze\b", cmd) and not (results.get(tid) or {}).get("is_error"):
            freeze = i
        if edit is None and _is_code_edit(name, args):
            edit = i
    return {"lane": lane, "freeze_step": freeze, "first_edit_step": edit,
            "lock_before_edit": freeze is not None and (edit is None or freeze < edit)}


def _example_ran(item: dict) -> bool:
    name = str(item.get("check", ""))
    base = name.rsplit("/", 1)[-1]
    return base.startswith(("accept-", "reject-", "accept_", "reject_")) and item.get("result") in ("pass", "fail")


def run_facts(meta: dict) -> dict:
    runs = (meta.get("factory_runs") or {}).get("runs") or []
    hist = [h for r in runs for h in r.get("history", [])]
    verdicts = [(h.get("detail") or {}) for h in hist if h.get("event") == "verdict"]
    return {"final_phase": ",".join(r.get("phase", "") for r in runs) or None,
            "verdicts": [v.get("verdict") for v in verdicts],
            "example_judged": any(_example_ran(item) for v in verdicts for item in v.get("evidence") or [])}


def score(trial: Path) -> dict:
    row = {"trial": trial.name}
    stream = trial / "agent" / "claude-code.txt"
    row.update(stream_facts(_events(stream)) if stream.is_file() else {"lane": None})
    meta = trial / "agent" / "bench-meta.json"
    if meta.is_file():
        info = json.loads(meta.read_text())
        row["harness_commit"] = info.get("harness_commit")
        row.update(run_facts(info))
    try:
        row["reward"] = json.loads((trial / "regrade" / "regrade.json").read_text()).get("reward")
    except (OSError, json.JSONDecodeError):
        row["reward"] = None
    return row


def main(argv: list[str]) -> int:
    for job in map(Path, argv):
        for result in sorted(job.glob("*/result.json")):
            print(json.dumps(score(result.parent)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
