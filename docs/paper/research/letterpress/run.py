"""Local serial queue histories. Each CLI call starts a new process."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import monotonic

from design.cases import cases, spare

PLUGIN = Path(sys.argv[1]).resolve()
START = monotonic()


def now():
    return round(monotonic() - START, 6)


class Trial:
    def __init__(self, path, case):
        self.out = dict(launch=now(), calls=[])
        self.root = path
        self.case = case
        self.backlog = path / "backlog"
        self.input = self.backlog / "alpha.md"
        self.ticket = path / ".factory/tickets/alpha/ticket.md"
        self.env = dict(PATH=os.environ["PATH"], HOME=str(path.parent), GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.devnull, PYTHONDONTWRITEBYTECODE="1")
        path.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "test")
        self.git("config", "user.email", "test@example.invalid")
        self.backlog.mkdir()
        self.input.write_text(case["before"])
        (self.backlog / "beta.md").write_text(spare())
        (path / "bins.py").write_text("def occupied(bins):\n    return len(bins)\n")
        self.commit("Original catalog")
        self.call("setup --portable")
        self.call(["config", "set-checks", "--test", "python3 -B -m unittest"])
        self.call("setup --portable --commit")
        self.call("queue sync")
        assert self.ticket.exists()
        if case["mode"] == "edited":
            with self.ticket.open("a") as local:
                local.write("\n## Local acceptance\n\nKeep wide margins.\n")
        if case["mode"] == "frozen":
            folder = self.ticket.parent / "examples"
            folder.mkdir()
            for name in ("accept-one.md", "reject-one.md"):
                (folder / name).write_text("# run: test -f built.txt\n")
            self.call("freeze alpha")
        self.commit("Intake")
        if case["mode"] == "active":
            self.call("begin alpha --session owner --lane fast")
            self.call("run job alpha --session owner --job print --state started")
        self.out.update(ready=now(), original=self.ticket.read_text())

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, env=self.env, text=True,
                                       stderr=subprocess.STDOUT, timeout=30).strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def call(self, cmd, required=True):
        args = cmd.split() if isinstance(cmd, str) else cmd
        start = now()
        p = subprocess.run([sys.executable, str(PLUGIN / "bin/factory"), *args],
                           cwd=self.root, env=self.env, capture_output=True, text=True, timeout=90)
        data = json.loads(p.stdout) if p.stdout.strip() else {}
        error = data.get("error", {}).get("code")
        self.out["calls"].append(dict(command=args, code=p.returncode, error=error, start=start, end=now()))
        if required and p.returncode:
            raise RuntimeError((args, error, p.stderr[:100]))
        return p.returncode, data

    def sync(self):
        return [(i["id"], i["class"]) for i in self.call("queue sync")[1]["items"]]

    def read(self):
        state = self.call("queue show")[1]
        entry = state["items"]["alpha"]
        return dict(inbox=state["inbox_total"], status=entry.get("status"), reason=entry.get("reason"),
                    events=[e["event"] for e in entry["history"]], text=self.ticket.read_text(),
                    selected=self.call("next --session fresh")[1]["ticket"])

    def change(self, text):
        self.input.write_text(text)
        first, second = self.sync(), self.sync()
        state = self.read()
        state.update(first=first, second=second, untouched=self.input.read_text() == text, observed=now())
        return state

    def probe(self):
        self.out["changed"] = self.change(self.case["after"])
        session = "owner" if self.case["mode"] == "active" else "fresh"
        self.out["focused"] = self.call(f"next --ticket alpha --session {session}")[1]["ticket"]
        self.out["claim"] = self.call("queue claim alpha", False)[0] == 0
        self.out["begin"] = self.call(f"begin alpha --session {session} --lane fast", False)[0] == 0
        self.out["begun_text"] = self.ticket.read_text()
        if self.case["mode"] == "active":
            cmd = "run job alpha --session owner --job print --state finished --exit-code 0"
            self.out["receipts"] = [self.call(cmd)[1]["recorded"] for _ in range(2)]
        if self.case["mode"] == "frozen":
            self.out["verified_lock"] = self.call("verify-lock alpha", False)[0] == 0

    def manual(self, sync):
        self.input.write_text(self.case["after"])
        if sync:
            self.sync()
            self.sync()
        self.out["imported"] = self.call("queue import alpha", False)[0] == 0
        self.out["retained"] = self.ticket.read_text() == self.out["original"]

    def recover(self, deliver):
        self.out["changed"] = self.change(self.case["after"])
        if deliver:
            self.commit("Apply updated source")
            self.call("begin beta --session side --lane fast")
            (self.root / "bins.py").write_text("def occupied(bins):\n    return sum(bool(items) for items in bins)\n")
            (self.root / "test_bins.py").write_text(
                "import unittest\nfrom bins import occupied\n\nclass Bins(unittest.TestCase):\n"
                "    def test_nonempty(self):\n        self.assertEqual(occupied([[], [1], [2], []]), 2)\n"
                "        self.assertEqual(occupied([]), 0)\n")
            self.commit("Count occupied bins")
            head = self.git("rev-parse", "HEAD")
            v = self.call("verify beta --session side --whole-suite", False)[1]
            s = self.call("seal beta --session side", False)[1]
            self.out["delivery"] = dict(verdict=v.get("verdict"), phase=s.get("phase"),
                                        same_revision=self.git("rev-parse", "HEAD") == head,
                                        tests=subprocess.run([sys.executable, "-B", "-m", "unittest"], cwd=self.root,
                                            env=self.env, capture_output=True, timeout=30).returncode)
        self.out["resolution"] = now()
        self.out["resolved"] = self.change(self.case["resolved"])
        self.out["restart"] = self.call("begin alpha --session fresh --lane fast", False)[0] == 0
        self.out["begun_text"] = self.ticket.read_text()


def run(name):
    with tempfile.TemporaryDirectory() as t:
        test = Trial(Path(t)/"project", cases()[name.split("-")[-1]])
        try:
            if name.startswith("manual-"):
                test.manual(name == "manual-edited")
            elif name.startswith("recover-"):
                test.recover(name == "recover-human")
            else:
                test.probe()
        except Exception as exc:
            test.out["failure"] = type(exc).__name__
            print(name, str(exc)[:160], file=sys.stderr)
        test.out["finished"] = now()
        return name, test.out


if __name__ == "__main__":
    names = [*cases(), "manual-human", "manual-edited", "recover-dependency", "recover-human"]
    with ThreadPoolExecutor(max_workers=4) as pool:
        histories = dict(pool.map(run, names))
    print(json.dumps(dict(schema=1, histories=histories, joined=now()), indent=2, sort_keys=True))
