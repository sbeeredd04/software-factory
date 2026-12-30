"""Exercise the checked-out portable verification kernel. No merge or host commands."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

SUITE = """import unittest
import product


class Existing(unittest.TestCase):
    def test_A(self):
        self.assertEqual(product.read("A"), 1)

    def test_B(self):
        self.assertEqual(product.read("B"), 1)
"""
LOCK = """# run: python3 -B -m unittest test_request.py
# at: test_request.py
import unittest
import product


class Request(unittest.TestCase):
    def test_new_service(self):
        self.assertEqual(product.request(), "ready")
"""


def run(plugin, first, second):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        kit=root/'kit'
        shutil.copytree(plugin,kit,ignore=shutil.ignore_patterns('__pycache__','.git'))
        folder=root/'project'
        folder.mkdir()
        env={k:v for k,v in os.environ.items() if not k.startswith(('GIT_','FACTORY_'))}
        env.update(GIT_CONFIG_GLOBAL=os.devnull,GIT_CONFIG_NOSYSTEM='1',
                   PYTHONDONTWRITEBYTECODE='1',PATH=str(Path(sys.executable).parent)+os.pathsep+env['PATH'])
        def call(*cmd):
            return subprocess.check_output(cmd,cwd=folder,text=True,env=env)
        def cli(*args):
            return json.loads(call(kit/'bin/factory',*args))
        def commit(errors,ready):
            (folder/'product.py').write_text(
                'def read(key):\n    return 0 if key in '+repr(errors)+' else 1\n\n\n'
                'def request():\n    return '+repr('ready' if ready else 'pending')+'\n')
            call('git','add','product.py','test_existing.py')
            call('git','commit','-qm','Deliver independent change' if ready else 'Base project')
            tests=subprocess.run(['python3','-B','-m','unittest'],cwd=folder,env=env,
                                 text=True,capture_output=True,timeout=15)
            names=re.findall(r'^FAIL: test_([AB]) ',tests.stderr,re.MULTILINE)
            assert names==list(errors) and tests.returncode==int(bool(errors)),tests.stderr[:180]
            return names
        call('git','init','-q','-b','main')
        for k,v in [('user.name','bench'),('user.email','bench'),('commit.gpgsign','false'),('core.hooksPath',os.devnull)]:
            call('git','config',k,v)
        (folder/'test_existing.py').write_text(SUITE)
        base=commit(first,False)
        cli('setup','--portable')
        cli('config','set-checks','--test','python3 -B -m unittest')
        cli('setup','--portable','--commit')
        session=['--session','factory-control']
        cli('begin','check',*session,'--ask','Add the requested independent service while protecting both readers.','--lane','fast')
        examples=folder/'.factory/tickets/check/examples'
        examples.mkdir(exist_ok=True)
        (examples/'accept-service.py').write_text(LOCK)
        (examples/'NO_REJECT.md').write_text('Constant service status. No rejected input in scope.\n')
        cli('freeze','check','--before-build')
        changed=commit(second,True)
        assert (folder/'test_existing.py').read_text()==SUITE
        verdict=cli('verify','check',*session,'--whole-suite')
        items={e['check']:e['result'] for e in verdict['evidence']}
        assert any(k.endswith('accept-service.py') and v=='pass' for k,v in items.items())
        return dict(base=base,changed=changed,added=sorted(set(changed)-set(base)),
                    items=items,verdict=verdict['verdict'],phase=verdict['phase'])


if __name__=='__main__':
    plugin=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[4]/'plugins/factory'
    print(json.dumps(dict(schema=1,controls=[run(plugin,x,y) for x,y in
                 [('A','A'),('A','AB'),('A','B'),('','B'),('A','')]]),indent=2,sort_keys=True))
