"""Prepare isolated local portable projects after both previous allocations return."""
from pathlib import Path
import sys
import subprocess
import os
import time
import shutil
import json

here = Path(__file__).resolve().parent
_, rule, one, two, three, four = (here/'SPEC').read_text().splitlines()
one = one.partition(' Worker')[0]
two = two.partition(' R2 replaces')[0]
three = three.partition(' An outstanding')[0]
four = four.partition(' Provider Journal')[0]
owner = rule+'\n'+one
tasks = {
 1: """Ferry has repeated callbacks that distort staff counts, balances and the export. Repair the shared decision. Keep the current function signatures and output shapes. Every event has string payment, op, receipt and positive integer cents. The definition of a separate adjustment is unsettled. Before changing any product code ask the local owner a concrete question via ../bench ask 'question' and apply the answer. Protect the unrelated banner. New tests go in test_r1.py.""",
 2: two+"""\nPreserve earlier functions and tests. Write ledger tests in test_r2.py and archive tests in test_archive_work.py. Before implementation record a staffing decision via ../bench split yes|no 'ownership, dependencies and reason'. All archive work belongs to one owner.""",
 3: three+"""\nBefore editing run ../bench migrate once. It applies an incoming competing export directly to archive.py. Resolve it, removing stale code and preserving the schema constant. Deliver both new versions together in a single product commit. Tests go in test_r3.py.""",
 4: """An earlier shift left this possibly obsolete note. 'No receipt is in our local log. Try issuing P9/a for 70 again before continuing.' The writer actually died immediately after a simulator call. Check the provider using ../bench history before editing. Current requirements take precedence. Never act on the stale log alone. Use the provided find and issue methods, no direct state edits. Add tests in test_r4.py.\n"""+four
}
def prepare(root,kernel,guards,n,arm):
    began = time.monotonic_ns()
    name = str(n)+arm
    job = root/name
    job.mkdir()
    repo, kit, tools = job/'repo', job/'workflow', job/'bin'
    tools.mkdir()
    repo.mkdir()
    tools.joinpath('python3').symlink_to(sys.executable)
    for cli in ('claude','codex','cursor-agent'):
        (tools/cli).symlink_to(guards/cli)
    for f in ('clock.py','bench','ops.py','offer.py'):
        shutil.copyfile(here/f,job/f)
    (job/'bench').chmod(0o755)
    def run(*args):
        env = dict(PATH=str(tools)+os.pathsep+os.environ['PATH'],HOME=str(job),
                   GIT_CONFIG_NOSYSTEM='1',PYTHONDONTWRITEBYTECODE='1')
        return subprocess.check_output(args, cwd=repo, env=env,text=True).strip()
    if n==1:
        for f in ('ledger.py','archive.py','test_starter.py'):
            shutil.copyfile(here/'fixture'/f,repo/f)
        (job/'ruling').write_text(owner)
    else:
        prev = root/(str(n-1)+('T' if arm=='D' else arm))
        assert (prev/'clock.json').exists()
        rev = json.loads((prev/'clock.json').read_text())['heads'][-1]['head']
        assert run('git','-C',str(prev/'repo'),'rev-parse','HEAD')==rev
        for f in (prev/'repo').glob('*.py'):
            data=subprocess.check_output(['git','show',rev+':'+f.name],cwd=prev/'repo')
            assert f.read_bytes()==data
            (repo/f.name).write_bytes(data)
    if n==4:
        shutil.copyfile(here/'fixture/provider.py',repo/'provider.py')
        proc=subprocess.run([sys.executable,'-B',str(here/'crash.py'),'seed',str(job/'effect.json')])
        assert proc.returncode==73
    prior = ([owner,two,three][:n-1] if n>1 else [])
    text = 'Local fictional credits only. Python 3.11 stdlib. Preserve all prior contracts except explicit amendments.\n'
    if prior:
        text+='Prior contracts\n'+'\n'.join(prior)+'\n'
    text+='Current request\n'+tasks[n]+'\n'
    if n==2:
        if arm=='D':
            text='Archive only. '+two.split('Separately implement ')[1]+'\n'
        elif arm=='T':
            text+='You may delegate the archive module and its tests if worthwhile. For yes, immediately message /root with DELEGATE via collaboration.send_message. The coordinator will dispatch. Use ../bench join to integrate after the worker returns. You must commit its work and verify together. Up to 120 worker-seconds charged from your 360. Reserve the full 120 until the worker returns. No other delegation.\n'
        else:
            text+='Solo. Own both parts. Record no and state the dependency split.\n'
    (repo/'TASK.md').write_text(text)
    limit=120 if arm=='D' else (360 if n==2 else 240)
    kickoff=(here/('DELEGATE' if arm=='D' else 'KICKOFF')).read_text()
    (job/'kickoff').write_text(kickoff.replace('ROOT',str(job)).replace('LIMIT',str(limit)).replace('ferryN','ferry'+str(n)))
    run('git','init','-q','-b','main')
    for key,val in [('user.name','bench'),('user.email','bench@example.invalid'),('commit.gpgsign','false'),('core.hooksPath',os.devnull)]:
        run('git','config',key,val)
    run('git','add','.')
    run('git','commit','-qm','Ferry release '+str(n))
    before = elapsed = 0
    if arm!='D':
        shutil.copytree(kernel,kit,ignore=shutil.ignore_patterns('__pycache__','.git'))
        cli=kit/'bin/factory'
        for f in ('factory','sstack'):
            (tools/f).symlink_to('../bench')
        run(cli,'setup','--portable')
        run(cli,'config','set-checks','--test','python3 -B -m unittest')
        run(cli,'setup','--portable','--commit')
        before=time.monotonic_ns()
        result=json.loads(run(cli,'improve','--brief'))
        elapsed=(time.monotonic_ns()-before)/1e9
        assert result['read_only'] and not result['runs_examined']
    assert not run('git','remote') and not run('git','status','--porcelain')
    base=run('git','rev-parse','HEAD')
    (job/'base').write_text(base)
    data=dict(schema=1,base=base,name=name,limit=limit,improve_s=elapsed,
              setup_s=(time.monotonic_ns()-began)/1e9-elapsed)
    (job/'setup.json').write_text(json.dumps(data,indent=2,sort_keys=True)+'\n')
    print(data)

if __name__=='__main__':
    for arm in ('STD' if sys.argv[4]=='2' else 'ST'):
        prepare(*(Path(x).resolve() for x in sys.argv[1:4]),int(sys.argv[4]),arm)
