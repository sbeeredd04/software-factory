"""Observe evidence for one criterion twice. Runs outside Stop and never changes the decision."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "plugins/factory"))
from factory_cli import progress, runs
from factory_cli.common import Context, FactoryError, _set_up_above, above, state_home


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def read_scope(project, files):
    result = {}
    for name in files:
        requested = Path(name)
        if requested.is_absolute() or ".." in requested.parts or not requested.parts:
            raise ValueError("invalid relative path")
        path = project / requested
        if path.resolve() != path or any(part in {".factory", ".git"} for part in requested.parts):
            raise ValueError("unsupported path")
        if path.is_file():
            with path.open("rb") as handle:
                result[name] = hashlib.file_digest(handle, "sha256").hexdigest()
        elif path.exists():
            raise ValueError("not a file")
        else:
            result[name] = None
    if not result or not all(result.values()):
        raise ValueError("no observed source")
    return digest(result)


def observe(project, ticket, criterion, files, cli=None):
    """Only operator-selected files and current-ticket records, kept in local memory."""
    project = project.resolve()
    executable = cli or ROOT / "plugins/factory/bin/factory"

    def read(*args):
        result = subprocess.run([executable, *args], cwd=project, capture_output=True,
                                text=True, check=True, timeout=10)
        return json.loads(result.stdout)

    try:
        run = read("run", "show", ticket)
        criterion_key = progress._key({"criterion": criterion}, "criterion")
        if not criterion_key or run["ticket"] != ticket:
            return None
        home = _set_up_above(project) or above(project)[-1]
        ctx = Context(project=home, plugin_root=ROOT/"plugins/factory", home=state_home(home))
        notes = progress.observations(ctx, run)
        content = read_scope(project, files)
        if subprocess.check_output(["git", "branch", "--show-current"], cwd=project,
                                   timeout=10, text=True).strip() != run["branch"]:
            return None
        relevant = {
            digest([n["outcome"], n["evidence"], n["change"]])
            for n in notes
            if progress._key(n, "criterion") == criterion_key
            and n["outcome"] in ("observed", "refuted")
        }
        if read("run", "show", ticket) != run:
            return None
        return dict(ticket=ticket, session=run["claim"]["session"],
                    scope=digest([project.as_posix(), criterion_key, sorted(files),
                                  run["base_sha"], run["branch"]]),
                    content=content, history=run["history"], notes=sorted(relevant))
    except (FactoryError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        return None


def evidence(history):
    pending, completed, decisions, checks = set(), set(), {}, {}
    for item in history:
        event = item["event"]
        detail = item.get("detail", {})
        if event == "job":
            job = runs._job_detail(detail["job"], detail["state"], detail.get("exit_code"))
            key = job["job"]
            if job["state"] == "started":
                pending.add(key)
            elif key in pending:
                pending.remove(key)
                completed.add((key, job["exit_code"]))
            elif (key, job["exit_code"]) not in completed:
                raise ValueError("unmatched receipt")
        elif event == "struck":
            decisions[detail["text"]] = detail["instead"]
        elif event == "advanced" and detail.get("from") == "parked" and detail.get("answer"):
            decisions[("resume", len(decisions))] = detail["answer"]
        elif event in ("verdict", "rerun"):
            if detail.get("from") == "integrate" and "evidence" not in detail:
                pairs = {(detail["check"],detail["verdict"])}
            else:
                pairs = {(row["check"], row["result"]) for row in detail["evidence"]}
            checks[detail["from"]] = digest([detail["verdict"], sorted(pairs), detail.get("binding")])
    return dict(reported_job_result=completed, decision_to_check=decisions,
                verdict_changed=checks, pending_jobs=pending)


def compare(before, after):
    """A signal describes evidence, never entitlement to another attempt."""
    unknown = {"schema": 1, "signal": "unknown", "changes": []}
    try:
        if any(not before[key] or before[key] != after[key] for key in ("ticket","session","scope")):
            return unknown
        old, new = before["history"], after["history"]
        if not isinstance(old, list) or not isinstance(new, list) or new[:len(old)] != old:
            return unknown
        if any(e["event"] in {"claimed","released","taken_over"} for e in new[len(old):]):
            return unknown
        first, last = evidence(old), evidence(new)
        changes = [key for key in first if first[key] != last[key]]
        if not before["content"] or not after["content"]:
            return unknown
        if before["content"] != after["content"]:
            changes.append("change_to_check")
        if set(after["notes"] or []) - set(before["notes"] or []):
            changes.append("reported_investigation")
        elif set(before["notes"] or []) - set(after["notes"] or []):
            return unknown
        return {"schema": 1, "signal": changes[0] if changes else "no_new_evidence", "changes": changes}
    except (TypeError, ValueError, AttributeError, KeyError, FactoryError):
        return unknown


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ticket")
    parser.add_argument("--criterion", required=True)
    parser.add_argument("--watch", nargs="+", required=True, metavar="FILE")
    parser.add_argument("--seconds", type=int, choices=range(1, 3601), metavar="1-3600", default=30)
    args = parser.parse_args()
    scope = (Path.cwd(), args.ticket, args.criterion, args.watch)
    first = observe(*scope)
    time.sleep(args.seconds)
    print(json.dumps(compare(first, observe(*scope)), sort_keys=True))


if __name__ == "__main__":
    main()
