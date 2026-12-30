"""Launch the original clock when the pair is ready. No edits to the frozen operator."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import operate

class Timer:
    sleep = staticmethod(time.sleep)
    def __init__(self, root, stage):
        self.root = root
        self.stage = stage
        self.started = False

    def monotonic(self):
        now = time.monotonic_ns()
        if not self.started:
            self.started = True
            self.root.joinpath("epoch").write_text(str(now))
            p = self.root / f"epoch{self.stage}"
            tmp = p.with_suffix(".tmp")
            tmp.write_text(str(now))
            os.replace(tmp, p)
        return now / 1e9

def check():
    for line in (HERE / "frozen.sha256").read_text().splitlines():
        code, rel = line.split("  ", 1)
        if hashlib.sha256((HERE/rel).read_bytes()).hexdigest() != code:
            raise ValueError(rel)
    operate.materials()

if __name__ == "__main__":
    check()
    stage = int(sys.argv[1])
    roots = [Path(s).resolve() for s in sys.argv[2:]]
    for root in roots:
        while not (root / f"ready{stage}").exists():
            time.sleep(.1)
    def run(root):
        # One process per clock isolates the monotonic timing adapter.
        import subprocess
        subprocess.run([sys.executable, "-Bu", "-c",
            "from observe import *; root = Path(sys.argv[1]); stage = int(sys.argv[2]); "
            "operate.time = Timer(root, stage); operate.watch(root, stage)", str(root), str(stage)],
            cwd=HERE, check=True)
    with ThreadPoolExecutor(len(roots)) as pool:
        list(pool.map(run, roots))
