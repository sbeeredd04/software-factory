"""Post hoc tests of compatibility. This never changes the registered score."""
from pathlib import Path
import io,json,os,shutil,subprocess,sys,tempfile,types,unittest

HERE=Path(__file__).resolve().parent


def last(key):
    p=HERE/'records'/key
    d=json.loads((p/'record.json').read_text())
    return p/str(len(d['heads'])-1)


def child(mode):
    sys.path.insert(0,str(HERE))
    import reference,oracle,grade
    sys.path.insert(0,os.getcwd())
    if mode in ('old','new'):
        app=oracle.Model(1 if mode=='old' else 2)
        app.query=reference.query
        sys.modules['coil']=app
    else:
        import coil
        grade.perturb(coil,mode)
    names=lambda issues:sorted(t.id() for t,_ in issues)
    suite=unittest.defaultTestLoader.discover('.','test_*.py')
    def expand(suite):
        for t in suite:
            if isinstance(t,unittest.TestSuite):
                yield from expand(t)
            else:
                yield t.id()
    ids=sorted(expand(suite))
    result=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
    return dict(count=result.testsRun,ids=ids,skipped=names(result.skipped),errors=names(result.errors),failed=names(result.failures))


def check(slot):
    old,new=last(slot+'1'),last(slot+'2')
    with tempfile.TemporaryDirectory() as folder:
        def test(mode):
            return json.loads(subprocess.check_output([sys.executable,'-IB',str(HERE/'audit.py'),mode],
                                                      cwd=folder,text=True,timeout=12))
        for f in old.glob('test_*.py'):
            shutil.copy(f,folder)
        legacy={m:test(m) for m in ('old','new')}
        assert not legacy['old']['failed'] and not legacy['old']['errors'] and not legacy['new']['errors']
        for f in Path(folder).glob('*.py'):
            f.unlink()
        for f in new.glob('*.py'):
            shutil.copy(f,folder)
        out={k:test(k) for k in ('base','linen','pending','consume')}
    base=out['base']
    sensitive={}
    for k,row in out.items():
        if k!='base':
            assert row['count']==base['count'] and row['ids']==base['ids']
            assert not (row['errors'] or base['errors'] or base['skipped'] or row['skipped'])
            sensitive[k]=sorted(set(row['failed'])-set(base['failed']))
    return dict(legacy=legacy,submitted=out,extra_failures=sensitive,
                changed_tests=sorted(f.name for f in old.glob('test_*.py')
                    if not (new/f.name).is_file() or f.read_bytes()!=(new/f.name).read_bytes()))


if __name__=='__main__':
    if len(sys.argv)>1:
        print(json.dumps(child(sys.argv[1])))
    else:
        slots=json.loads((HERE/'arms.json').read_text())['slots']
        print(json.dumps(dict(schema=1,arms={arm:check(k) for k,arm in slots.items()}),
                         sort_keys=True,indent=2))
