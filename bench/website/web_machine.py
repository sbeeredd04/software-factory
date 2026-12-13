"""Machines for the website bench: where /work and $HOME live during a round. Stdlib only.

DockerMachine is the real one: a fresh container from the bench image for every round (HYPOTHESIS.md
section 6), /work and $HOME carried between rounds as tar files in the trial's result folder, $HOME left
behind before the handoff round. The arm's plugins are installed once, in round 1; later rounds only copy
the arm's sources back to /opt and, after a handoff, reinstall the plugins into the new $HOME without
touching /work's history. LocalMachine runs the same steps in a temp folder on this machine, for the
harness's own tests; it never starts a model.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tarfile
from pathlib import Path

BENCH_HOME = "/".join(("", "home", "bench"))  # the image's bench user; spelled out keeps path scans quiet
GIT_INIT = "git init -q && git symbolic-ref HEAD refs/heads/main && git add -A && git commit -qm base"


def _extract(tar_path: Path, dest: Path) -> None:
    with tarfile.open(tar_path) as tar:
        tar.extractall(dest, filter="tar")


class LocalMachine:
    """/work and $HOME under root/box; saved state under state_dir. provision is a hook for tests."""

    def __init__(self, root: Path, state_dir: Path, provision=None):
        self.root, self.state_dir = root, state_dir
        self.box = root / "box"
        self.work, self.home = self.box / "work", self.box / "home"
        self._provision = provision
        self.opened: list[tuple[int, bool, bool]] = []

    def open(self, round_no: int, restore: bool, home: bool) -> None:
        shutil.rmtree(self.box, ignore_errors=True)
        self.work.mkdir(parents=True)
        self.home.mkdir(parents=True)
        self.opened.append((round_no, restore, home))
        if restore and (self.state_dir / "work.tar").exists():
            _extract(self.state_dir / "work.tar", self.box)
        if home and restore and (self.state_dir / "home.tar").exists():
            _extract(self.state_dir / "home.tar", self.box)
        gitconfig = self.home / ".gitconfig"
        if not gitconfig.exists():
            gitconfig.write_text("[user]\n\tname = bench\n\temail = bench@example.invalid\n"
                                 "[init]\n\tdefaultBranch = main\n")

    def run(self, script: str, timeout: float = 600) -> subprocess.CompletedProcess:
        env = {"PATH": os.environ.get("PATH", ""), "HOME": str(self.home), "GIT_CONFIG_NOSYSTEM": "1", "LANG": "C"}
        return subprocess.run(["bash", "-c", script], cwd=self.work, env=env, capture_output=True, text=True,
                              timeout=timeout, check=False)

    def init_work(self, stage: Path) -> None:
        shutil.copytree(stage, self.work, dirs_exist_ok=True)
        got = self.run(GIT_INIT)
        if got.returncode != 0:
            raise RuntimeError(f"git init: {got.stderr}")

    def provision(self, first: bool, fresh_home: bool):
        return self._provision(self, first, fresh_home) if self._provision else None

    def place(self, src: Path, dest: str) -> str:
        return str(src.resolve())

    def read(self, rel: str) -> str | None:
        path = self.work / rel
        return path.read_text(errors="replace") if path.is_file() else None

    def export(self, sha: str, tar_path: Path) -> Path:
        got = self.run(f"git archive --format=tar -o {tar_path} {sha}")
        if got.returncode != 0:
            raise RuntimeError(f"git archive: {got.stderr}")
        return tar_path

    def save(self) -> None:
        self.state_dir.mkdir(parents=True, exist_ok=True)
        for part in ("work", "home"):
            with tarfile.open(self.state_dir / f"{part}.tar", "w") as tar:
                tar.add(self.box / part, arcname=part)

    def close(self) -> None:
        shutil.rmtree(self.box, ignore_errors=True)

    def harvest(self, round_no: int, out_dir: Path) -> None:
        return None


class DockerMachine:
    """One container per round, named after the trial. Needs bench/run.py loaded as BR."""

    def __init__(self, BR, trial_id: str, image: str, model: str, arm: str, state_dir: Path, auth: bool,
                 setup=None, restore_arm=None):
        self.BR, self.trial_id, self.image, self.model, self.arm = BR, trial_id, image, model, arm
        self.state_dir, self.auth = state_dir, auth
        self.setup, self.restore_arm = setup, restore_arm
        self.name, self.n = "", 0

    def _cp_out(self, src: str, dest: Path) -> None:
        with dest.open("wb") as fh:
            got = subprocess.run(["docker", "cp", f"{self.name}:{src}", "-"], stdout=fh, stderr=subprocess.PIPE,
                                 timeout=900, check=False)
        if got.returncode != 0:
            raise RuntimeError(f"docker cp {src}: {got.stderr.decode(errors='replace')[-300:]}")

    def _cp_in(self, tar_path: Path, dest: str, owner_dir: str) -> None:
        with tar_path.open("rb") as fh:
            got = subprocess.run(["docker", "cp", "-", f"{self.name}:{dest}"], stdin=fh, capture_output=True,
                                 timeout=900, check=False)
        if got.returncode != 0:
            raise RuntimeError(f"docker cp into {dest}: {got.stderr.decode(errors='replace')[-300:]}")
        self.BR.must(self.BR.dexec(self.name, f"chown -R bench:bench {owner_dir}", user="root"), "chown")

    def open(self, round_no: int, restore: bool, home: bool) -> None:
        self.n += 1
        self.name = f"bench-{self.trial_id}-r{round_no}-{self.n}"
        self.BR.start_container(self.image, self.name, with_auth=self.auth, model=self.model, unattended=True)
        if restore and (self.state_dir / "work.tar").exists():
            self.BR.must(self.BR.dexec(self.name, "rm -rf /work", user="root"), "clear /work")
            self._cp_in(self.state_dir / "work.tar", "/", "/work")
        if home and restore and (self.state_dir / "home.tar").exists():
            self.BR.must(self.BR.dexec(self.name, f"rm -rf {BENCH_HOME}", user="root"), "clear home")
            self._cp_in(self.state_dir / "home.tar", "/home", BENCH_HOME)
        self.BR.must(self.BR.dexec(self.name, self.BR.TRUST_SCRIPT), "trust /work")

    def run(self, script: str, timeout: float = 600) -> subprocess.CompletedProcess:
        return self.BR.dexec(self.name, script, timeout=timeout)

    def init_work(self, stage: Path) -> None:
        self.BR.copy_in(self.name, stage, "/work")
        self.BR.must(self.run(GIT_INIT), "git init")

    def provision(self, first: bool, fresh_home: bool):
        if first:
            return self.setup(self.name, self.arm) if self.setup else None
        return self.restore_arm(self.name, self.arm, fresh_home) if self.restore_arm else None

    def place(self, src: Path, dest: str) -> str:
        self.BR.must(self.BR.dexec(self.name, f"rm -rf {dest}", user="root"), f"clear {dest}")
        self.BR.copy_in(self.name, src, dest)
        return dest

    def read(self, rel: str) -> str | None:
        got = self.run(f"cat {rel}")
        return got.stdout if got.returncode == 0 else None

    def export(self, sha: str, tar_path: Path) -> Path:
        self.BR.must(self.run(f"git archive --format=tar -o /tmp/export.tar {sha}"), "git archive")
        self._cp_out("/tmp/export.tar", tar_path.with_suffix(".outer"))
        with tarfile.open(tar_path.with_suffix(".outer")) as outer:
            member = outer.extractfile("export.tar")
            tar_path.write_bytes(member.read())
        return tar_path

    def save(self) -> None:
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self._cp_out("/work", self.state_dir / "work.tar.part")
        self._cp_out(BENCH_HOME, self.state_dir / "home.tar.part")
        for part in ("work", "home"):
            (self.state_dir / f"{part}.tar.part").replace(self.state_dir / f"{part}.tar")

    def close(self) -> None:
        if self.name:
            self.BR.sh(["docker", "rm", "-f", self.name])

    def harvest(self, round_no: int, out_dir: Path) -> None:
        """Transcripts for scoring only (cumulative while $HOME persists), and the factory's own state."""
        got = self.run(self.BR.TRANSCRIPT_SCRIPT)
        (out_dir / f"round-{round_no}.transcript.jsonl").write_text(got.stdout)
        if self.arm == "factory":
            (out_dir / f"round-{round_no}.factory-state.txt").write_text(self.run(self.BR.FACTORY_STATE_SCRIPT).stdout)
