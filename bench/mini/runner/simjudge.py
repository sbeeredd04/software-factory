"""Optional model judge for the simulated user (simuser.py), validated in lab H32-H34.

Off by default: bench/run.py --simuser-judge keywords (the default) never imports a model. With
--simuser-judge model, one clean sidecar container per bench run (the run's --image, started with
`sleep infinity`, auth by variable name only, named bench-judge-<stamp>, removed at the end even on
failure) answers `claude -p` calls; the judge never runs in a trial container, whose plugins differ
by arm, and never on the host.

Per answered round the judge gets judge_prompt_v2.txt (a verbatim copy of the lab's
h32/prompt_v2.txt) with {REQS} = every requirement as "id: text" (never answer or keywords) and
{MSG} = render_message(): the agent's final message as is, plus the round's new denied
AskUserQuestion questions in one fixed block. That block goes beyond H32-H34, which judged the
final message text alone.

Three calls per round (VOTES); each call is retried up to ATTEMPTS times when it fails (timeout,
non-JSON output, is_error, or no {"asked": [...]} object in the reply; the LAST such object
counts, since a model that corrects itself prints two). A requirement is judged asked when at
least MIN_VALID calls name it, as h32/majority.py does; a round with fewer than MIN_VALID valid
votes raises BenchError, so a run never falls back to keywords silently.

Offline replay (no model, no Docker): python3 simjudge.py replay RUN1.jsonl RUN2.jsonl RUN3.jsonl
reads three judge_in.py output files and prints the majority rows, like h32/majority.py.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from typing import Callable

from dockerbox import BenchError, auth_vars, must, sh
from summary import parse_result

PROMPT = Path(__file__).resolve().parent / "judge_prompt_v2.txt"
DEFAULT_MODEL = "claude-sonnet-5-5"
MODES = ("keywords", "model")
VOTES = 3
MIN_VALID = 2
ATTEMPTS = 3
CALL_TIMEOUT = 180
DENIED_HEADER = "Questions asked with the AskUserQuestion tool:"


def prompt_sha256() -> str:
    return hashlib.sha256(PROMPT.read_bytes()).hexdigest()


def render_message(text: str, denied: list[str]) -> str:
    """The final message unchanged; with new denied questions, a blank line, DENIED_HEADER and one
    "- question" line each."""
    if not denied:
        return text
    block = "\n".join([DENIED_HEADER, *(f"- {q}" for q in denied)])
    return f"{text}\n\n{block}" if text else block


def build_prompt(template: str, reqs: list[dict], message: str) -> str:
    """Same substitution order as h32/judge_in.py: {REQS}, then {MSG}."""
    listed = "\n".join(f"{r['id']}: {r['text']}" for r in reqs)
    return template.replace("{REQS}", listed).replace("{MSG}", message)


def parse_last_json(text: str) -> dict | None:
    """The last JSON object in text with an "asked" key, if that is a list of strings; else None
    (a malformed last object fails the call rather than reviving one it superseded)."""
    decoder = json.JSONDecoder()
    found, pos = None, 0
    while (start := text.find("{", pos)) != -1:
        try:
            obj, end = decoder.raw_decode(text, start)
        except json.JSONDecodeError:
            pos = start + 1
            continue
        if isinstance(obj, dict) and "asked" in obj:
            found = obj
        pos = end
    asked = found.get("asked") if found else None
    return found if isinstance(asked, list) and all(isinstance(a, str) for a in asked) else None


def parse_call(stdout: str, valid: set[str]) -> tuple[list[str] | None, float]:
    """(asked ids within valid, or None on a failed call; the call's reported cost)."""
    data = parse_result(stdout or "")  # as run_agent reads a result: whole output, else last JSON line
    if not data:
        return None, 0.0
    cost = data.get("total_cost_usd")
    cost = float(cost) if isinstance(cost, (int, float)) else 0.0
    if data.get("is_error") is True:
        return None, cost
    obj = parse_last_json(str(data.get("result") or ""))
    return (None if obj is None else sorted(set(obj["asked"]) & valid)), cost


def majority(votes: list[list[str] | None]) -> list[str]:
    """Ids named by at least MIN_VALID votes; a failed vote (None) names nothing."""
    counts = Counter(rid for vote in votes if vote is not None for rid in set(vote))
    return sorted(rid for rid, n in counts.items() if n >= MIN_VALID)


class Judge:
    """call(prompt) runs one `claude -p` and returns its CompletedProcess."""

    def __init__(self, call: Callable[[str], subprocess.CompletedProcess], model: str = DEFAULT_MODEL,
                 template: str | None = None):
        self.call, self.model, self.last_error = call, model, ""
        self.template = PROMPT.read_text() if template is None else template

    def vote(self, prompt: str, valid: set[str]) -> tuple[list[str] | None, float]:
        cost = 0.0
        for _ in range(ATTEMPTS):
            try:
                proc = self.call(prompt)
            except subprocess.TimeoutExpired:
                self.last_error = "host timeout"
                continue
            asked, spent = parse_call(proc.stdout, valid)
            cost += spent
            if asked is not None and proc.returncode == 0:
                return asked, cost
            self.last_error = f"exit {proc.returncode}: {(proc.stdout or proc.stderr or '').strip()[-300:]}"
        return None, cost

    def __call__(self, reqs: list[dict], message: str) -> dict:
        prompt = build_prompt(self.template, reqs, message)
        valid = {r["id"] for r in reqs}
        votes, cost = [], 0.0
        for _ in range(VOTES):
            asked, spent = self.vote(prompt, valid)
            votes.append(asked)
            cost += spent
        if sum(v is not None for v in votes) < MIN_VALID:
            raise BenchError(f"simuser judge: fewer than {MIN_VALID} of {VOTES} calls gave a valid reply; "
                             f"last failure: {self.last_error}")
        return {"asked": majority(votes), "votes": votes, "cost": round(cost, 6)}


class Sidecar:
    """One clean container for judge calls; removed on exit, also when its body raises."""

    def __init__(self, image: str, stamp: str, model: str, env=os.environ):
        self.image, self.model, self.env = image, model, env
        self.name = f"bench-judge-{stamp}"

    def __enter__(self) -> "Sidecar":
        names = auth_vars(self.env)
        if not names:
            raise BenchError("simuser judge: no auth variable set for the sidecar")
        args = ["docker", "run", "-d", "--rm", "--name", self.name]
        for var in names:
            args += ["--env", var]
        try:
            must(sh(args + [self.image, "sleep", "infinity"]), "start judge sidecar")
            must(sh(["docker", "exec", "-u", "root", self.name, "bash", "-c",
                     "mkdir -p /judge && chown bench:bench /judge"]), "judge workdir")
        except BaseException:
            self.close()
            raise
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def close(self) -> None:
        sh(["docker", "rm", "-f", self.name])

    def call(self, prompt: str) -> subprocess.CompletedProcess:
        """The prompt goes on stdin, never in argv; flags as in h32/judge_in.py. coreutils timeout
        inside the container, so a hung call is killed there too, not only its docker client."""
        args = ["docker", "exec", "-i", "-u", "bench", "-w", "/judge", self.name,
                "timeout", "--kill-after=5", str(CALL_TIMEOUT), "claude", "-p",
                "--output-format", "json", "--max-turns", "1", "--permission-mode", "dontAsk",
                "--model", self.model]
        return subprocess.run(args, input=prompt, capture_output=True, text=True, timeout=CALL_TIMEOUT + 30,
                              check=False)


def mode(opts) -> str:
    return getattr(opts, "simuser_judge", "keywords") or "keywords"


def start(stack: ExitStack, opts, stamp: str) -> Judge | None:
    """The run's judge, its sidecar entered on stack; None for keywords or a dry run."""
    if mode(opts) != "model" or opts.dry_run:
        return None
    box = stack.enter_context(Sidecar(opts.image, stamp, opts.judge_model))
    return Judge(box.call, opts.judge_model)


def for_trial(opts) -> Judge | None:
    judge = getattr(opts, "judge", None)
    if mode(opts) == "model" and judge is None:
        raise BenchError("--simuser-judge model but no judge sidecar was started")
    return judge if mode(opts) == "model" else None


def row_fields(opts) -> dict:
    if mode(opts) != "model":
        return {"simuser_judge": "keywords"}
    return {"simuser_judge": "model", "judge_model": opts.judge_model, "judge_prompt_sha256": prompt_sha256(),
            "judge_cost_usd": 0.0, "judge_votes": []}


def replay(paths: list[Path]) -> list[dict]:
    """Majority rows from judge_in.py output files (id, asked, ok, cost), in the first file's order."""
    runs = [{row["id"]: row for row in map(json.loads, p.read_text().splitlines())} for p in paths]
    out = []
    for key in runs[0]:
        rows = [run[key] for run in runs]
        votes = [row["asked"] if row.get("ok", True) else None for row in rows]
        out.append({"id": key, "asked": majority(votes), "ok": all(row.get("ok", True) for row in rows),
                    "cost": sum(row.get("cost") or 0 for row in rows)})
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Offline replay of three judge runs (no model, no Docker).")
    ap.add_argument("command", choices=["replay"])
    ap.add_argument("runs", nargs=VOTES, type=Path)
    opts = ap.parse_args(argv)
    for row in replay(opts.runs):
        print(json.dumps(row))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
