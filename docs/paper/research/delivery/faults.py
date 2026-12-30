"""Which broken return values do the submitted tests catch?"""
import ast
import json
import re
import tempfile
from pathlib import Path

from score import HERE, check, encode, fingerprint


def cases(product):
    folder = HERE / "fixtures" / product
    module = ast.parse((folder / "repo" / "app.py").read_text())
    cls, = [c for c in module.body if isinstance(c, ast.ClassDef)]
    before = [f.name for f in cls.body if isinstance(f, ast.FunctionDef) and not f.name.startswith("_")]
    after = re.findall(r"^\d+\. (\w+)\(", (folder / "request.md").read_text(), re.M)
    if len(after) != (12 if product == "kiosk" else 7):
        raise ValueError("Incomplete request mapping")
    return cls.name, {"existing": before, "added": after}


def broken(cls, method):
    return f"""
_original = {cls}.{method}
def _discard_return(self, *args, **kwargs):
    _original(self, *args, **kwargs)
    return None
{cls}.{method} = _discard_return
"""


def run():
    data = {}
    for record in sorted((HERE / "records").glob("*.json")):
        product = record.stem.split("-")[0]
        cls, methods = cases(product)
        fixture = HERE / "fixtures" / product
        key = json.loads(record.read_text())["commits"][-1]["snapshot"]
        text = (record.parent / "sources" / (key + ".json")).read_text()
        if fingerprint(text) != key:
            raise ValueError("Snapshot changed")
        sources = json.loads(text)["sources"]
        outputs = {}
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            for name, body in sources.items():
                if Path(name).name != name or not name.endswith(".py"):
                    raise ValueError("Unexpected file")
                (repo / name).write_text(body)
            (repo / "oracle.py").write_bytes((fixture / "oracle.py").read_bytes())
            original = [test.stem for test in sorted((fixture / "repo").glob("test*.py"))]
            if any(sources[t + ".py"] != (fixture / "repo" / (t + ".py")).read_text() for t in original):
                raise ValueError("Changed baseline tests")
            worker = [Path(k).stem for k in sources if k.startswith("test") and Path(k).stem not in original]
            if not worker or not check(repo, *worker) or not check(repo) or not check(repo, *original, "oracle"):
                raise ValueError("Unmutated tests must pass")
            for label, names in methods.items():
                missed, excluded, inherited, new_only = [], [], [], []
                for name in names:
                    (repo / "app.py").write_text(sources["app.py"] + "\n" + broken(cls, name))
                    if not check(repo, *original, "oracle", require_verdict=True):
                        if not check(repo, *original, require_verdict=True):
                            inherited.append(name)
                        if not check(repo, *worker, require_verdict=True):
                            new_only.append(name)
                        if check(repo, require_verdict=True):
                            missed.append(name)
                    else:
                        excluded.append(name)
                count = len(names) - len(excluded)
                outputs[label] = {
                    "inherited": inherited, "worker_tests": new_only, "detected": count - len(missed),
                    "out_of": count, "excluded": excluded, "missed": missed,
                }
        data[record.stem] = outputs
    return {"schema": 1, "runs": data}


if __name__ == "__main__":
    print(encode(run()), end="")
