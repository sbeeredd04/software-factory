"""Run the independent larger sizing check using the same clock and recorder."""
import hashlib
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from replay import capture, check, recorder
from observe import sampler


def manifest():
    paths = ["../expanded/inputs.sha256", "../expanded/calibration/room.json", "../calibration.sha256", "../calibration/room.json", "run.py", "pilot.py",
             "versions.json", "timer.py", "clock.py", "PROTOCOL.md"]
    paths += ["calibration/"+s for s in ("line_oracle.py","rate_oracle.py","grid_oracle.py",
              "qa_oracle.py","page_oracle.py","sheet_oracle.py","qa.md","page.md","sheet.md","repo/channel.py","repo/test_original.py","request.md")]
    return "".join(hashlib.sha256((HERE/f).read_bytes()).hexdigest()+"  "+f+"\n" for f in sorted(paths))


if __name__ == "__main__":
    check(True)
    for source in ("versions.json", "timer.py", "clock.py", "calibration/line_oracle.py",
                   "calibration/rate_oracle.py", "calibration/grid_oracle.py"):
        assert (HERE/source).read_bytes() == (HERE.parent/source).read_bytes()
    if sys.argv[1:] == ["--freeze"]:
        print(manifest(), end="")
        raise SystemExit
    assert manifest() == (HERE/"inputs.sha256").read_text()
    recorder.HERE = sampler.HERE = sampler.clock.HERE = HERE
    folder = HERE/"calibration/records"
    if sys.argv[1:] == []:
        print(recorder.encode(recorder.replay(folder, True)), end="")
    elif sys.argv[1] == "--record":
        capture(Path(sys.argv[2]).resolve(), folder, True)
    else:
        assert sys.argv[2] in ("prior", "pstack")
        sampler.observe(Path(sys.argv[1]).resolve(), "calibration", sys.argv[2])
