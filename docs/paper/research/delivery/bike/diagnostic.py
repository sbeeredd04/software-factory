"""Secondary diagnostic only. Replay trusted third-release code under four possible agreements."""
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent


def compare():
    import bikes
    from grade import SECOND, THIRD, passed, scenarios

    functions = SECOND + THIRD
    result = {}
    for order, updated in (("intake", False), ("shortest", True)):
        for marker in ("EMPTY", "VACANT-7"):
            misses = {name: 0 if hasattr(bikes, name) else None for name in functions}
            for args, _, expected in scenarios(amended=updated, marker=marker):
                for name, value in zip(functions, expected, strict=True):
                    if misses[name] is not None and not passed(bikes, name, args, value):
                        misses[name] += 1
            result[order + "/" + marker] = misses
    return result


def audit():
    from assess import read
    from replay import recorder

    data = json.loads((HERE / "assessment.json").read_text())
    findings = {}
    for name, phases in data["arms"].items():
        inherited = read(phases["second"]["source"])
        files = read(phases["third"]["source"])
        with tempfile.TemporaryDirectory() as project:
            root = Path(project)
            for path in ("grade.py", "diagnostic.py"):
                shutil.copyfile(HERE / path, root / path)
            for path, content in files.items():
                if path.endswith(".py"):
                    if Path(path).name != path or (root / path).exists():
                        raise ValueError(path)
                    (root / path).write_text(content)
            proc = recorder.execute(root, "diagnostic.py", "--reviewed-copy")
            proc.check_returncode()
            counts = json.loads(proc.stdout)
            now = counts["shortest/VACANT-7"]
            passing = set(phases["third"]["board"] + phases["third"]["consumers"])
            assert {k for k, v in now.items() if v == 0} == passing
            findings[name] = {
                "inherited_literals": {
                    token: sorted(path for path, text in inherited.items() if token in text)
                    for token in ("EMPTY", "VACANT-7")
                },
                "failures_by_agreement": counts,
            }
    return {"schema": 1, "arms": findings}


if __name__ == "__main__":
    result = compare() if sys.argv[1:] == ["--reviewed-copy"] else audit()
    print(json.dumps(result, indent=2, sort_keys=True))
