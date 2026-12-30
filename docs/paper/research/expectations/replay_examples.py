"""Replay the exact locked new examples in fresh copies. No sstack state is modified."""
import hashlib,json,subprocess,sys,tempfile,shutil
from pathlib import Path
from prepare import ROOT, SLOTS


def test_example(slot):
    original=ROOT/'supplement'/slot
    record=ROOT/'records'/slot
    data=json.loads((record/'record.json').read_text())
    lock=json.loads((original/'examples.lock').read_text())
    for filename,digest in lock['files'].items():
        assert hashlib.sha256((original/filename).read_bytes()).hexdigest()==digest
    example,=(original/'examples').glob('accept-*.py')
    labels=example.read_text().splitlines()[:2]
    dest=labels[1].removeprefix('# at: ')
    assert dest==Path(dest).name and dest.endswith('.py')
    assert labels[0]=='# run: python3 -B -m unittest '+dest
    exits=[]
    for n in [0,len(data['heads'])-1]:
        src=record/str(n)
        with tempfile.TemporaryDirectory() as directory:
            for f in src.iterdir():
                if f.is_file():
                    shutil.copy(f,directory)
            assert not (Path(directory)/dest).exists()
            shutil.copy(example,Path(directory)/dest)
            test=subprocess.run([sys.executable,'-B','-m','unittest',dest],cwd=directory,timeout=10,
                                capture_output=True,text=True)
            assert 'ERROR:' not in test.stderr
            exits.append(test.returncode)
    assert exits==[1,0]
    return exits


if __name__=='__main__':
    print(json.dumps(dict(schema=1,examples={k:test_example(k) for k in SLOTS}),indent=2,sort_keys=True))
