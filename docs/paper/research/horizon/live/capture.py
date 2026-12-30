"""Capture only local product, test and public documentation files after a timed release."""
import json
import hashlib
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def capture(root, stage):
    data = root/"records"
    receipt = json.loads((data/f"r{stage}.json").read_text())
    snapshots = {}
    def read(*args):
        return subprocess.check_output(["git", "-c", "core.hooksPath=/dev/null", *args],
                                       cwd=root/"work", timeout=10)
    for row in receipt["changes"]:
        rev = row["head"]
        paths = read("ls-tree","--name-only","-z",rev).decode().split("\0")
        files = {}
        for path in paths:
            if "/" in path or not path.endswith((".py",".md")) or path in ("AGENTS.md","CLAUDE.md"):
                continue
            if not read("ls-tree",rev,"--",path).startswith(b"100"):
                raise ValueError(path)
            files[path] = read("show",f"{rev}:{path}").decode()
        snapshots[rev] = files
    final = snapshots[receipt["changes"][-1]["head"]].get("relay.py","").encode()
    assert final == (data/f"r{stage}.py").read_bytes()
    assert hashlib.sha256(final).hexdigest() == receipt["sha256"]
    events = [e for line in (root/"events.jsonl").read_text().splitlines()
              if (e := json.loads(line))["release"] == stage]
    commands = []
    if (root/"commands.jsonl").exists():
        commands = [json.loads(line) for line in (root/"commands.jsonl").read_text().splitlines()]
        # Adapter times are relative to each epoch. Archive one slice before advancing.
        offset = sum(len(json.loads(p.read_text())["commands"])
                     for p in (HERE/"records"/root.name).glob("r*.json")
                     if int(p.stem[1:]) < stage)
        commands = commands[offset:]
    evidence = []
    for path in sorted((root/"work/.factory/runs").glob("*.json")):
        history = json.loads(path.read_text())["history"]
        for item in history:
            d = item.get("detail") or {}
            if item["event"] == "verdict" and (d.get("binding") or {}).get("head") in snapshots:
                checks = [{"check":r["check"], "result":r["result"]} for r in d.get("evidence",[])]
                evidence.append(dict(event="verdict", ticket=path.stem, checks=checks,
                                     verdict=d["verdict"], head=d["binding"]["head"]))
            if item["event"] == "report" and d["head"] in snapshots:
                evidence.append(dict(event="report",ticket=path.stem,head=d["head"],verdict=d["verdict"]))
    result = dict(schema=1, evidence=evidence, receipt=receipt, snapshots=snapshots, inbox=events, commands=commands)
    if stage == 4:
        resets = root/"replacement.jsonl"
        result["replacement"] = [json.loads(line) for line in resets.read_text().splitlines()] if resets.is_file() else []
    return result


if __name__ == "__main__":
    stage = int(sys.argv[1])
    for name in sys.argv[2:]:
        root = Path(name).resolve()
        out = HERE/"records"/root.name
        out.mkdir(exist_ok=True,parents=True)
        with (out/f"r{stage}.json").open("x") as f:
            print(json.dumps(capture(root,stage),indent=2,sort_keys=True),file=f)
