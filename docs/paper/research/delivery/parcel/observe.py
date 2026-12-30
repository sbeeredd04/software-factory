"""Adapt Bike's portable setup and HEAD sampler for this multi-release handoff study."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from bike import observe as sampler

if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    for name in ("clock.py", "timer.py"):
        assert (HERE/name).read_bytes() == (HERE.parent/"bike"/name).read_bytes()
    sampler.HERE = sampler.clock.HERE = HERE
    sampler.observe(root, *sys.argv[2:])

read_trace = sampler.read_trace
