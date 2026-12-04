"""Stop hook: block while background work is still running.

Standalone on purpose. The factory CLI imports it, and the bench baseline arm runs this
file with python so both arms share one decision. It does not import the rest of the kernel.
"""

from __future__ import annotations

import json
import os
import sys

REASON = "Background tasks are still running. Wait for them to finish before stopping."


def pending(event: dict) -> bool:
    """True when the Stop event still has background work."""
    tasks = event.get("background_tasks", event.get("backgroundTasks"))
    if tasks is None:
        return False
    if isinstance(tasks, (list, tuple, dict, set)):
        return len(tasks) > 0
    if isinstance(tasks, bool):
        return tasks
    if isinstance(tasks, (int, float)):
        return tasks > 0
    if isinstance(tasks, str):
        text = tasks.strip()
        return bool(text) and text not in ("0", "[]", "{}", "null", "false")
    return bool(tasks)


def block_body() -> dict:
    return {"decision": "block", "reason": REASON}


def _parse(raw: str) -> dict:
    if not raw.strip():
        return {}
    try:
        event = json.loads(raw)
    except json.JSONDecodeError:
        sys.stderr.write("factory stop: stdin is not JSON; not blocking\n")
        return {}
    if not isinstance(event, dict):
        sys.stderr.write("factory stop: stdin is not a JSON object; not blocking\n")
        return {}
    return event


def log_fired(blocked: bool) -> None:
    """Append one line when FACTORY_STOP_LOG is set, so a trial can see that Stop ran."""
    path = os.environ.get("FACTORY_STOP_LOG")
    if not path:
        return
    line = json.dumps({"fired": True, "blocked": blocked}) + "\n"
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(line)
    except OSError as exc:
        sys.stderr.write(f"factory stop: could not write the log: {exc}\n")


def evaluate(raw: str) -> bool:
    """Parse a Stop event, record that the hook ran, and say whether to block."""
    blocked = pending(_parse(raw))
    log_fired(blocked)
    return blocked


def main() -> int:
    if evaluate(sys.stdin.read()):
        sys.stdout.write(json.dumps(block_body()) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
