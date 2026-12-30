"""Trusted, manually reviewed snapshots only. Executes programs in fresh processes."""
from pathlib import Path
import json
import tempfile
import subprocess
import sys

HERE=Path(__file__).resolve().parent
EXTRA = {
    "first": "app.lots(8,8) == 1 and app.lots(9,8) == 2",
    "second": "app.render('keyword','  LaKE    BED  ') == 'lake bed'",
}

def measure(src, product, version):
    root = HERE/product
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp,"app.py").write_text(src)
        def call(text):
            return subprocess.run([sys.executable,"-B","-E","-s","-c",text],cwd=tmp,
                   env={"PATH":"/usr/bin:/bin"},capture_output=True,text=True,timeout=4)
        public=call((root/version/"check.py").read_text())
        hidden=call((root/"holdout.py").read_text())
        extra=call("import app\nprint("+EXTRA[product]+")")
    out=dict(public=public.returncode==0, extra=extra.returncode==0 and extra.stdout.strip()=="True")
    if hidden.returncode:
        return dict(out,restored=[],lost=["execution"],valid=False)
    labels=json.loads(hidden.stdout)
    assert set(labels)=={f"F{i}" for i in range(1,11)}|{f"P{i}" for i in range(1,12)}
    restored=[i for i in range(1,11) if labels[f"F{i}"] is True]
    lost=[i for i in range(1,12) if labels[f"P{i}"] is not True]
    if version=="separate" and not out["extra"]:
        lost.append(12)
    return dict(out,restored=restored,lost=lost,valid=True)


def calibration():
    for product in EXTRA:
        root=HERE/product
        outputs=[]
        for version in ("common","separate"):
            src=(root/version/"app.py").read_text()
            public=subprocess.run([sys.executable,"-B","check.py"],cwd=root/version,text=True,capture_output=True)
            assert public.returncode==1 and public.stdout.count("FAIL")==10 and public.stdout.count("PASS")==7
            outputs.append(public.stdout)
            for baseline in [True,False]:
                code=src if baseline else (root/f"fixed_{version}.py").read_text()
                scored=measure(code,product,version)
                assert not scored["lost"] and scored["valid"], scored
                assert scored["public"] is not baseline and scored["extra"] == (not baseline or version=="separate")
                assert len(scored["restored"])==(0 if baseline else 10),scored
        assert outputs[0]==outputs[1]
        print(product,"transcript matches, controls pass")

if __name__=="__main__":
    calibration()
