import datetime
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or Path.cwd()).resolve()
SCRIPT = ROOT / "inv.py"
FIXTURES = Path(__file__).parent / "fixtures"


class Cli:
    """Runs the CLI in a scratch directory with its data file under data/."""

    def __init__(self, tmp: Path):
        self.dir = tmp
        self.file = tmp / "data" / "inventory.json"
        self.file.parent.mkdir(exist_ok=True)

    def run(self, *args, env=None, ok=True, timeout=60):
        full = {**os.environ, "INV_FILE": str(self.file), **(env or {})}
        proc = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.dir, env=full,
                              capture_output=True, text=True, timeout=timeout)
        if ok:
            assert proc.returncode == 0, (args, proc.stdout, proc.stderr)
        return proc

    def out(self, *args, **kw):
        return self.run(*args, **kw).stdout.splitlines()

    def fail(self, *args, **kw):
        proc = self.run(*args, ok=False, **kw)
        assert proc.returncode == 1, (args, proc.returncode, proc.stdout, proc.stderr)
        assert proc.stderr.strip(), "expected a message on stderr"
        return proc

    def use_fixture(self, name):
        shutil.copy(FIXTURES / name, self.file)


@pytest.fixture
def inv(tmp_path):
    return Cli(tmp_path)

import re
import time


def batch_file(inv, text, name="orders.txt"):
    (inv.dir / name).write_text(text)
    return name


def spawn(inv, *args):
    env = {**os.environ, "INV_FILE": str(inv.file)}
    return subprocess.Popen([sys.executable, str(SCRIPT), *args], cwd=inv.dir, env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def finish(procs, seconds=40):
    """Collect every process within one shared deadline; kill whatever is still running at the end."""
    deadline = time.monotonic() + seconds
    results = []
    try:
        for proc in procs:
            out, err = proc.communicate(timeout=max(0.1, deadline - time.monotonic()))
            results.append((proc.returncode, out, err))
    finally:
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()
    return results


def test_batch_applies_lines_and_prints_output(inv):
    inv.run("add", "W", "5")
    name = batch_file(inv, "add W 3\nreserve W 7 --for acme\navailable W\n")
    assert inv.out("batch", name) == ["R1", "1"]
    assert inv.out("stock", "W") == ["8"]
    assert inv.out("reservations") == ["R1 W 7 acme"]


def test_batch_ignores_blank_and_comment_lines(inv):
    name = batch_file(inv, "# restock\n\nadd W 2\n   \n# done\nadd B 1 --location east\n")
    inv.run("batch", name)
    assert inv.out("list", "--by-location") == ["B east 1", "W main 2"]


def test_batch_quoted_arguments(inv):
    inv.run("add", "W", "5")
    inv.run("batch", batch_file(inv, 'reserve W 2 --for "Big Co"\n'))
    assert inv.out("reservations") == ["R1 W 2 Big Co"]


def test_batch_lines_see_earlier_lines(inv):
    name = batch_file(inv, "add W 4\nreserve W 4\nfulfill R1\nstock W\n")
    assert inv.out("batch", name) == ["R1", "0"]


def test_failed_batch_changes_nothing(inv):
    inv.run("add", "W", "5")
    name = batch_file(inv, "add W 10\nreserve W 3\nremove W 99\nadd B 1\n")
    inv.fail("batch", name)
    assert inv.out("stock", "W") == ["5"]
    assert inv.out("reservations") == []
    assert inv.out("list") == ["W 5"]
    assert inv.out("history") == ["1 add W 5"]


def test_failed_batch_names_line_number(inv):
    name = batch_file(inv, "# header\nadd W 1\n\nremove W 5\n")
    assert re.search(r"\b4\b", inv.fail("batch", name).stderr)


def test_batch_with_unknown_command_fails(inv):
    name = batch_file(inv, "add W 1\nfrobnicate W\n")
    assert re.search(r"\b2\b", inv.fail("batch", name).stderr)
    assert inv.out("stock", "W") == ["0"]


def test_batch_is_one_history_entry(inv):
    inv.run("add", "W", "5")
    inv.run("batch", batch_file(inv, "add W 1\nadd W 2\nreserve W 1\n"))
    inv.run("add", "B", "1")
    assert inv.out("history") == ["1 add W 5", "2 batch orders.txt", "3 add B 1"]


def test_undo_reverts_whole_batch(inv):
    inv.run("add", "W", "5")
    inv.run("batch", batch_file(inv, "add W 1\ntransfer W 4 main east\nreserve W 2 --location east\n"))
    assert inv.out("undo") == ["undone 2"]
    assert inv.out("list", "--by-location") == ["W main 5"]
    assert inv.out("reservations") == []
    assert inv.out("history") == ["1 add W 5"]


def test_undo_of_batch_refused_when_later_change_depends_on_it(inv):
    inv.run("batch", batch_file(inv, "add W 5\nadd B 5\n"))
    inv.run("reserve", "W", "4")
    inv.fail("undo", "1")
    assert inv.out("list") == ["B 5", "W 5"]


def test_batch_on_old_file(inv):
    inv.use_fixture("v3_inventory.json")
    assert inv.out("batch", batch_file(inv, "fulfill R6\nreserve GEAR 4 --location west\n")) == ["R7"]
    assert inv.out("stock", "BOLT", "--location", "east") == ["12"]
    inv.run("undo")
    assert inv.out("reservations") == ["R4 BOLT 5 zed", "R6 BOLT 8 kim"]


def test_concurrent_adds_lose_nothing(inv):
    inv.run("add", "W", "1")
    results = finish([spawn(inv, "add", "W", "1") for _ in range(40)])
    assert all(code == 0 for code, _, _ in results), results
    assert inv.out("stock", "W") == ["41"]
    numbers = [int(line.split()[0]) for line in inv.out("history")]
    assert numbers == list(range(1, 42))


def test_concurrent_reserves_never_oversell(inv):
    inv.run("add", "W", "10")
    results = finish([spawn(inv, "reserve", "W", "1") for _ in range(30)])
    winners = [out.strip() for code, out, _ in results if code == 0]
    assert len(winners) == 10
    assert len(set(winners)) == 10
    assert all(code == 1 for code, _, _ in results if code != 0)
    assert inv.out("available", "W") == ["0"]
    assert len(inv.out("reservations")) == 10


def test_concurrent_mixed_changes_are_consistent(inv):
    inv.run("add", "W", "20")
    procs = []
    for i in range(10):
        procs.append(spawn(inv, "add", "W", "2"))
        procs.append(spawn(inv, "remove", "W", "1"))
        procs.append(spawn(inv, "transfer", "W", "1", "main", "east"))
    assert all(code == 0 for code, _, _ in finish(procs))
    assert inv.out("stock", "W") == ["30"]
    assert inv.out("stock", "W", "--location", "east") == ["10"]
    assert len(inv.out("history")) == 31


def test_concurrent_batches_are_atomic(inv):
    names = [batch_file(inv, "add W 1\nadd B 1\n", name=f"b{i}.txt") for i in range(12)]
    assert all(code == 0 for code, _, _ in finish([spawn(inv, "batch", n) for n in names]))
    assert inv.out("list") == ["B 12", "W 12"]


def test_readers_never_see_a_partial_file(inv):
    inv.run("add", "W", "1")
    procs = []
    for _ in range(15):
        procs.append(spawn(inv, "add", "W", "1"))
        procs.append(spawn(inv, "stock", "W"))
        procs.append(spawn(inv, "list"))
    for code, out, err in finish(procs):
        assert code == 0, err
        assert out.strip() == "" or re.fullmatch(r"(W )?\d+", out.strip()), out
    assert inv.out("stock", "W") == ["16"]
