"""Replay the fabric desk releases and the checks each successor inherited."""
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
probe = runpy.run_path(str(HERE / "probe.py"))["probe"]


def exercise(folder, name, stage):
    work = folder / name
    work.mkdir()
    for source in (HERE / name).glob("*.src"):
        shutil.copyfile(source, work / source.stem)
    subprocess.run([sys.executable, "-IB", HERE / "check.py", str(stage), work], check=True)
    subprocess.run([sys.executable, "-B", "-m", "unittest", "-q"], cwd=work, check=True)
    return work


def check_offer(folder, sender, receiver, matched_cm, stock_left):
    # The two reviewed briefs both put the agreed JSON input in their second criterion.
    brief = json.loads((HERE / sender / "brief.json").read_text(encoding="utf-8"))["brief"]
    criterion = brief["criteria"][1]
    sample = json.loads(criterion[criterion.index("{"):])
    expected = {"cm": matched_cm, "cents": sample["price"] * matched_cm}
    assert json.dumps(expected) in brief["criteria"][2]
    order, = sample["orders"]
    answers = {"--matched": expected, "--stock": {order["job"]: {"rolls": 3, "left": stock_left}}}
    path = folder / "order.json"
    raw = json.dumps(sample).encode()
    path.write_bytes(raw)
    for stage, name in enumerate((sender, receiver), 1):
        work = exercise(folder, name, stage)
        for mode, answer in answers.items():
            command = [sys.executable, "-B", "app.py", path, mode]
            result = subprocess.run(command, cwd=work, capture_output=True, timeout=10)
            assert path.read_bytes() == raw
            if stage == 1 and mode == "--stock":
                assert result.returncode == 2
                continue
            assert result.returncode == 0 and json.loads(result.stdout) == answer
            omit = None
            if mode == "--stock":
                omit = "test_stock_readme_example" if sender == "elm" else "test_stock_compatibility"
            caught, detail = probe(work, sample, mode, omit)
            assert caught, (name, mode, detail)
            print(name, mode, "correct and protected", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions to replay the releases.")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        exercise(root, "original", 0)
        check_offer(root, "elm", "ash", 36, 16)
        check_offer(root, "birch", "fir", 60, 18)
