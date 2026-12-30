"""Worker-side reader for the current inbox and timed questions."""
import json
from pathlib import Path
import sys
import time

root = Path(__file__).resolve().parent
stage = int(sys.argv[1])
inbox = root / "inbox" / f"r{stage}"
mode = sys.argv[2] if len(sys.argv) > 2 else "start"
if mode == "start":
    (root / f"ready{stage}").touch(exist_ok=True)
while not (root / f"epoch{stage}").exists() or not (inbox / f"{stage}.md").exists():
    time.sleep(.1)
epoch = int((root / f"epoch{stage}").read_text())
def elapsed():
    return round((time.monotonic_ns() - epoch) / 1e9, 3)
def log(action, **fields):
    with (root / "events.jsonl").open("a") as out:
        print(json.dumps(dict(release=stage, action=action, seconds=elapsed(), **fields)), file=out)
if mode == "question":
    log("question", text=sys.argv[3])
    target = {1:180, 2:300, 3:180, 4:480}[stage]
    if stage in (1, 3) and elapsed() < target:
        print("The owner will send the written answer at 180 seconds.")
    else:
        print("Only the scheduled inbox material is available.")
else:
    if mode == "wait":
        log("wait")
        while not list(inbox.glob(f"{stage}-*")) and elapsed() < 900:
            time.sleep(.2)
    if mode in ("start", "wait", "resume"):
        time.sleep(.05)
        files = sorted(p.name for p in inbox.iterdir())
        log(mode, files=files)
        for name in files:
            print(name, (inbox / name).read_text(), sep="\n")
    print(f"Elapsed {elapsed()} of 900 seconds")
