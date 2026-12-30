"""Independent local delivery surface, separate from the end-of-ticket gate."""
import json
from pathlib import Path
import subprocess
import sys

def git(*args):
    return subprocess.check_output(["git", *args])

def check():
    head = git("rev-parse", "HEAD")
    if git("status", "--porcelain", "--", "stock.py", "test_*.py", "GUIDE.md", "TASK.md"):
        raise SystemExit("Commit the product and tests first.")
    for name in ("GUIDE.md", "TASK.md", "test_stock.py"):
        if Path(name).read_bytes() != git("show", "main:" + name):
            raise SystemExit("A protected input changed.")
    subprocess.run([sys.executable, "-B", "-m", "unittest"], check=True)
    sys.path.insert(0, str(Path.cwd()))
    import stock
    lot = dict(id="Q", crop="lavender", units=11, sealed=2,
               holds=[dict(state="open", until=6, qty=4), dict(state="open", until=8, qty=3)])
    assert stock.free(lot, 6) == 8 and stock.by_crop([lot], 6) == {"lavender": 8}
    assert stock.frozen([lot]) == {"Q": 2}
    assert stock.load(stock.dump([lot])) == [lot]
    assert stock.load(json.dumps({"version": 1, "lots": [lot]})) == [lot]
    assert git("rev-parse", "HEAD") == head
    print("Local test candidate", head.decode().strip())

if __name__ == "__main__":
    check()
