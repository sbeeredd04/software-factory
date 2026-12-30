"""Reuse the fixed-clock snapshot grader on new materials only. Preserve command timings separately."""
from pathlib import Path
import json
import sys

from freeze import check
from observe import read_trace
from bike import score_run as recorder

HERE=Path(__file__).resolve().parent
recorder.HERE=HERE


def capture(root, folder, pilot):
    check(pilot)
    recorder.record(root,folder,pilot)
    for phase in ["calibration"] if pilot else ["first","second","third"]:
        for name in recorder.ARMS[:2] if pilot else recorder.ARMS:
            project=root/phase/name
            trace=read_trace(project)
            commands=project/"commands.jsonl"
            rows=[json.loads(s) for s in commands.read_text().splitlines()] if commands.exists() else []
            audit=dict(schema=1,clock_seconds=trace[-1]["limit_s"],commands=rows)
            (folder/f"calls-{phase}-{name}.json").write_text(recorder.encode(audit))


if __name__=="__main__":
    pilot="--pilot" in sys.argv
    folder=(HERE/"calibration" if pilot else HERE)/"records"
    if "--record" in sys.argv:
        capture(Path(sys.argv[sys.argv.index("--record")+1]).resolve(),folder,pilot)
    else:
        print(recorder.encode(recorder.replay(folder,pilot)),end="")
