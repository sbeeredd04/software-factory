"""Use the same fixed clock for new inputs. A clean fetch never imports local run state."""
from pathlib import Path
import json
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from marina import observe as clock

read_trace = clock.read_trace
clock.HERE = HERE
checkout = clock.restart
setup = clock.prepare


def adapters(root, plugin):
    (root/"bin").mkdir()
    if plugin:
        for name in ("sstack","factory"):
            wrapper = root/"bin"/name
            shutil.copyfile(HERE/"timer.py", wrapper)
            wrapper.chmod(0o755)


def first(root, fixture, plugin):
    repo, base = setup(root, fixture, None)
    if plugin:
        def run(*args):
            return subprocess.check_output(args, cwd=repo, text=True).strip()
        run("git","switch","-q","main")
        cli=plugin/"bin/sstack"
        run(cli,"setup","--portable")
        run(cli,"config","set-checks","--test","python3 -m unittest")
        run(cli,"setup","--portable","--commit")
        health=json.loads(run(cli,"doctor"))
        assert health["healthy"] and health["profile"]=="portable"
        assert not (repo/".claude").exists() and not run("git","status","--porcelain")
        base=run("git","rev-parse","HEAD")
    adapters(root, plugin)
    return repo, base


def restart(root, first_root, plugin):
    repo, base = checkout(root, first_root, None)
    if plugin:
        def run(*args):
            return subprocess.check_output(args, cwd=repo, text=True).strip()
        run("git","switch","-q","main")
        cli = plugin/"bin/sstack"
        restored = json.loads(run(cli,"setup","--portable"))
        assert set(restored["created"]) <= {".factory/tickets/", ".factory/runs/", ".factory/cache/"}
        assert run("git","rev-parse","HEAD")==base and not run("git","status","--porcelain")
        assert json.loads(run(cli,"doctor"))["healthy"]
    adapters(root, plugin)
    return repo, base


if __name__=="__main__":
    clock.prepare = first
    clock.restart = restart
    clock.observe(Path(sys.argv[1]).resolve(),*sys.argv[2:])
