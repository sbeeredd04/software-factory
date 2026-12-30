import runpy
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / 'tests'))
from conftest import project, cli, git
from test_runs import T, start
from test_progress import add

def test_observer_called_from_watched_sources(project, cli):
    path = Path.cwd() / 'scripts/observe_progress.py'
    if not path.is_file():
        return
    tool = runpy.run_path(str(path))
    git(project, 'switch', '-c', 'feat/x')
    start(cli, project)
    src = project / 'src'
    src.mkdir()
    (src / 'charges.py').write_text("a = 1")
    args = (src, T, 'No blanks', ['charges.py'])
    old = tool['observe'](*args)
    assert add(cli, project, criterion='No blanks',outcome='refuted')[0] == 0
    result = tool['compare'](old, tool['observe'](*args))
    assert result['signal'] != 'no_new_evidence'
