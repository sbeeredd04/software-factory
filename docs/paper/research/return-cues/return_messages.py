"""Count private decision reminders in disposable attended sessions. Python 3.11+ and Git."""
import argparse
import json
import os
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

# Name, decision replaced, variation. Two hooks and a separate next call per case.
MUSEUM = [
    ("stable", None, ""), ("elsewhere", "courtyard", "alias"), ("sibling", "posters", ""),
    ("pending", "floorplan", "pending"), ("identical", "floorplan", "same"),
    ("unfocused", "floorplan", "unfocused"), ("goal", "floorplan", ""),
    ("labelled", "floorplan", "alias"), ("intermediate", "wayfinding", "alias"),
]
SHIPPING = [("activated", "delivery", ""), ("lookalike", "delivery-trace", ""), ("proposal", "delivery", "pending")]
EXPECTED = {"goal", "labelled", "intermediate", "activated"}


def snapshot(folder):
    return {p.relative_to(folder): (p.stat().st_ino, p.stat().st_mtime_ns, p.stat().st_mode,
                                    p.read_bytes() if p.is_file() else None) for p in folder.rglob("*")}


def measure(root, scratch, case, shipping):
    name, target, mode = case
    host, goal, leaf = ("depot", "delivery", "barcode") if shipping else ("studio", "floorplan", "legend")
    worker = "late shift" if shipping else ("evening desk" if mode in ("alias", "pending", "same") else host)
    focused = mode != "unfocused"
    graph = ({"delivery": ["barcode"], "delivery-trace": [], "barcode": []} if shipping else
             {"floorplan": ["layout", "posters"], "layout": ["wayfinding"], "wayfinding": ["symbols"],
              "symbols": ["legend"], "legend": [], "posters": [], "courtyard": []})
    decisions = [goal, "delivery-trace"] if shipping else [goal, "wayfinding", "posters", "courtyard"]
    home, project = scratch / name / "home", scratch / name / "project"
    home.mkdir(parents=True)
    (project / "backlog").mkdir(parents=True)
    stamp = "2026-01-01T00:01:30Z"
    env = dict(HOME=str(home), TMPDIR=str(home), PATH=os.pathsep.join([str(scratch / "guard"), str(Path(sys.executable).parent),
               "/usr/bin", "/bin"]), PYTHONDONTWRITEBYTECODE="1", PYTHONNOUSERSITE="1", GIT_CONFIG_NOSYSTEM="1",
               GIT_CEILING_DIRECTORIES=str(scratch), GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0",
               GIT_AUTHOR_NAME="Example", GIT_COMMITTER_NAME="Example", GIT_AUTHOR_EMAIL="test@example.invalid",
               GIT_COMMITTER_EMAIL="test@example.invalid", GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp,
               FACTORY_NOW=stamp, CLAUDE_CODE_SESSION_ID=host)
    cli = [sys.executable, "-B", str(root / "plugins/factory/bin/factory"), "--project", str(project)]

    def call(*args, git=False, event=None):
        cmd = (["git"] if git else cli) + list(args)
        result = subprocess.run(cmd, cwd=project, env=env, text=True, input=json.dumps(event) if event else "",
                                capture_output=True, timeout=30)
        if result.returncode or (home / "unexpected-host").exists() or (not git and result.stderr):
            raise RuntimeError(f"{name} {args[0]} failed, exit {result.returncode}")
        return None if git else json.loads(result.stdout)

    call("init", "-q", "-b", "main", git=True)
    for key, needs in graph.items():
        after = f"after: [{', '.join(needs)}]\n" if needs else ""
        (project / "backlog" / f"{key}.md").write_text(f"---\ntitle: Prepare {key}\nstatus: open\n{after}---\n\nPrivate task acacia990.\n")
    artifact = project / ("barcode.py" if shipping else "outside-notes.md")
    artifact.write_text("def label(n):\n    return 'sku-' + str(n)\n" if shipping else "umber351\n")
    call("add", "-A", git=True)
    call("commit", "-qm", "Create sample project", git=True)
    call("setup", "--portable", "--commit")
    call("queue", "sync")
    if focused:
        call("focus", "--session", host, "--ticket", goal)
    owner = ("--session", worker)
    call("begin", leaf, *owner, "--lane", "fast")
    if not shipping:
        call("run", "job", leaf, *owner, "--job", "proofing", "--state", "started")

    def decide(key, text, *extra):
        return call("intent", "append", "--type", "decision", "--source", "prompt" if shipping else "developer",
                    "--ticket", key, "--text", text, *extra)["id"]

    old = "Include falcon287 in the code." if shipping else "Display the flat code quartz601."
    new = "Replace the sorting prefix with kiosk589." if shipping else "Keep the opaque plan off the display code basil442."
    ids = {key: decide(key, old) for key in decisions}
    if shipping:
        artifact.write_text("def label(n):\n    return 'falcon287-' + str(n)\n")
        call("add", "barcode.py", git=True)
        call("commit", "-qm", "Print sorting prefix", git=True)
        call("run", "advance", leaf, "verify", *owner)
    if target:
        pending = mode == "pending"
        change = decide(target, old if mode == "same" else new, "--supersedes", ids[target], *(["--pending"] if pending else []))
        log = call("intent", "show")
        assert any(x["id"] == change for x in log["pending" if pending else "active"])
        assert any(x["id"] == ids[target] for x in log["active"]) == pending

    before, results = snapshot(home.parent), []
    for kind in ("status", "checkpoint", "next"):
        payload = dict(session_id=host, cwd=str(project))
        payload.update(dict(hook_event_name="SessionStart", source="resume") if kind == "status" else
                       dict(hook_event_name="PreCompact", trigger="auto"))
        start = time.perf_counter()
        if kind == "next":
            data = call(kind, *(["--ticket", goal] if focused else []), *owner)
        else:
            data = call(kind, "--hook", event=payload)
        ms = round((time.perf_counter() - start) * 1000, 3)
        assert before == snapshot(home.parent), name
        assert not any(token in json.dumps(data) for token in ("acacia990", "umber351", "quartz601", "basil442",
                       "falcon287", "kiosk589", str(scratch), "opaque plan", "flat code", "sorting prefix")), name
        if kind == "next":
            assert data["ticket"] == leaf
            text = data["reason"]
        else:
            if kind == "checkpoint":
                assert data["checkpoints"] == []
            text = data["resume"] if kind == "checkpoint" else data["hookSpecificOutput"]["additionalContext"]
            phase = "verify" if shipping else "build"
            assert f"Resume run {leaf}: phase {phase}" in text and "claim live" in text and "attempts 0/3" in text
            assert (f"Run factory next --ticket {goal} --session {shlex.quote(worker)}." in text) == focused
            if not shipping:
                assert "Started jobs proofing, current state unknown." in text and "before launching again" in text
        verify = text.index(f"factory verify {leaf} --session {shlex.quote(worker)}")
        action = verify if shipping else text.index("finish the change")
        assert action <= verify
        cue = text.find("intent show")
        timely = (0 <= cue < action and text.count("intent show") == 1 and f"A decision for {target} changed" in text[:cue]
                  and "privately" in text[:action])
        results.append(dict(case=name, command=kind, required=name in EXPECTED, visible=cue >= 0, timely=timely, ms=ms))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Trusted local sstack checkout")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without Python optimization so the checks remain active.")
    root = args.source.resolve()
    version = json.loads((root / "plugins/factory/.claude-plugin/plugin.json").read_text())["version"]
    os.umask(0o077)
    start = time.perf_counter()
    rows = []
    with tempfile.TemporaryDirectory(prefix="return-check-") as tmp:
        scratch = Path(tmp).resolve()
        (scratch / "guard").mkdir()
        for tool in ("claude", "cursor", "cursor-agent", "codex", "gh"):
            path = scratch / "guard" / tool
            path.write_text('#!/bin/sh\n: > "$HOME/unexpected-host"\nexit 99\n')
            path.chmod(0o700)
        for cases, shipping in ((MUSEUM, False), (SHIPPING, True)):
            for case in cases:
                rows.extend(measure(root, scratch, case, shipping))
    report = dict(version=version, elapsed_s=round(time.perf_counter() - start, 3), cases=len(MUSEUM) + len(SHIPPING))
    for group, labels in (("hooks", {"status", "checkpoint"}), ("next", {"next"})):
        selected = [r for r in rows if r["command"] in labels]
        wanted = [r for r in selected if r["required"]]
        controls = [r for r in selected if not r["required"]]
        report[group] = dict(eligible=len(wanted), timely=sum(r["timely"] for r in wanted), controls=len(controls),
                             unexpected=sum(r["visible"] for r in controls), seconds=round(sum(r["ms"] for r in selected) / 1000, 4))
    print(json.dumps(dict(report, observations=rows), indent=2))


if __name__ == "__main__":
    main()
