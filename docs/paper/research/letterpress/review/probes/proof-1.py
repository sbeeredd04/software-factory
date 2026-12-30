from pathlib import Path
import json, subprocess, sys
def test_restored_input_cannot_drop_dependency(tmp_path):
    cli = Path.cwd() / 'plugins' / 'factory' / 'bin' / 'factory'
    def git(*args):
        subprocess.run(['git', *args], cwd=tmp_path, capture_output=True, check=True)
    def run(*args):
        p = subprocess.run([sys.executable, str(cli), *args], cwd=tmp_path, capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)
    git('init','-q','-b','main')
    git('config','user.name','test')
    git('config','user.email','test@example.invalid')
    source = tmp_path / 'backlog/a1.md'
    source.parent.mkdir()
    source.write_text('---\ntitle: Labels\n---\nPrint 12.\n')
    git('add','.')
    git('commit','-qm','Initial')
    assert run('setup','--portable','--commit')[0] == 0
    assert run('queue','sync')[0] == 0
    git('add','.factory/tickets')
    git('commit','-qm','Intake')
    source.write_text('---\ntitle: Labels\nafter: [missing]\n---\nPrint 18.\n')
    assert run('queue','sync')[0] == 0
    git('restore','.factory/tickets/a1/ticket.md')
    run('queue','sync')
    status, result = run('begin','a1','--session','replacement','--lane','fast')
    assert status != 0, 'Worker accepted an assignment with an unmet prerequisite'
