import runpy
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / 'tests'))
from conftest import project, cli, git
from test_runs import T, start
from test_progress import add, cache

def test_malformed_progress_cannot_crash_the_reader(project, cli):
    path = Path.cwd() / 'scripts/observe_progress.py'
    if not path.is_file():
        return
    tool = runpy.run_path(str(path))
    git(project, 'switch', '-c', 'feat/x')
    start(cli, project)
    assert add(cli, project, criterion='No blanks',outcome='refuted')[0] == 0
    args = (project, T, 'No blanks', ['README.md'])
    old = tool['observe'](*args)
    assert old is not None
    cache(project).write_text('bogus')
    assert 'observations_unreadable' in cli(project, 'progress', T)[1]['signals']
    assert tool['compare'](old, tool['observe'](*args))['signal'] == 'unknown'
