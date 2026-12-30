"""Post hoc. Restore one changed function at a time in a disposable submission."""
import ast
import json
from pathlib import Path
from inputs.grader import measure

HERE=Path(__file__).resolve().parent


def functions(source):
    return {f.name:f for f in ast.parse(source).body if isinstance(f,ast.FunctionDef)}


def analyze(source,product,version):
    original=(HERE/"inputs"/product/version/"app.py").read_text()
    base,done=functions(original),functions(source)
    assert set(base)==set(done)
    changed=[name for name in done if ast.dump(base[name])!=ast.dump(done[name])]
    def restore(names):
        lines=source.splitlines(keepends=True)
        for name in sorted(names,key=lambda n:done[n].lineno,reverse=True):
            f=base[name]
            lines[done[name].lineno-1:done[name].end_lineno]=original.splitlines(keepends=True)[f.lineno-1:f.end_lineno]
        scored=measure("".join(lines),product,version)
        assert scored["valid"] and not scored["lost"]
        return sorted(set(range(1,11))-set(scored["restored"]))
    assert restore([])==[]
    assert restore(changed)==list(range(1,11))
    return {key:restore([key]) for key in changed}


def study():
    settings=json.loads((HERE/"layout.json").read_text())["trials"]
    submissions=json.loads((HERE/"terminal.json").read_text())["terminal"]
    rows={}
    for key,setting in settings.items():
        rows[key]=analyze(submissions[key]["source"],setting["product"],setting["version"])
    return dict(schema=1,lost_if_restored=rows)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True))
