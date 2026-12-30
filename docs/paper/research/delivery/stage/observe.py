"""Clean checkouts, receipt-aware command adapters and an isolated service journal."""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from bike import observe as sampler
from freeze import check

read_trace = sampler.read_trace


def install(root, plugin):
    folder = root / "bin"
    folder.mkdir()
    if plugin:
        for cmd in ("sstack", "factory"):
            shutil.copyfile(HERE.parent/"receipt_timer.py", folder/cmd)
            (folder/cmd).chmod(0o755)
    if root.parent.name != "calibration":
        shutil.copyfile(HERE/"desk.py", folder/"desk")
        (folder/"desk").chmod(0o755)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    phase, arm = sys.argv[2:]
    check(phase == "calibration")
    sampler.HERE = sampler.clock.HERE = HERE
    sampler.adapters = install
    sampler.observe(work, phase, arm)
