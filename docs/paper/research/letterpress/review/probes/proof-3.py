from pathlib import Path
import json
import subprocess
import sys


def test_corrected_source_on_fresh_branch(tmp_path):
    plugin = Path.cwd() / 'plugins/factory/bin/factory'
    def git(*args):
        subprocess.run(['git', *args], cwd=tmp_path, check=True, capture_output=True)

    def call(*args, required=True):
        ret = subprocess.run([sys.executable, str(plugin), *args], cwd=tmp_path, capture_output=True, text=True)
        if required:
            assert ret.returncode == 0, ret.stdout
        return ret.returncode, json.loads(ret.stdout)

    git('init', '-q', '-b', 'main')
    git('config', 'user.name', 'test')
    git('config', 'user.email', 'test@example.invalid')
    git('commit', '--allow-empty', '-qm', 'initial')
    call('setup', '--portable', '--commit')
    source = tmp_path / 'backlog' / 'receipt.md'
    source.parent.mkdir()
    def save(number):
        source.write_text(f'---\ntitle: Receipt preview\n---\nPrint {number} labels.\n')
    save(12)
    call('queue', 'sync')
    git('add', '.')
    git('commit', '-qm', 'Import initial preview')
    save(18)
    git('add', 'backlog')
    git('commit', '-qm', 'Developer corrects the requirement')
    git('switch', '-qc', 'intake')
    call('queue', 'sync')
    call('queue', 'sync')
    ticket = tmp_path / '.factory/tickets/receipt/ticket.md'
    git('add', '.factory/tickets')
    git('commit', '--allow-empty', '-qm', 'Refresh imported copy')
    git('switch', '-q', 'main')
    call('queue', 'sync')
    call('queue', 'sync')
    call('queue', 'import', 'receipt', required=False)
    code, start = call('begin', 'receipt', '--lane', 'fast', '--session', 'replacement', required=False)
    assert code or '18 labels' in ticket.read_text(), 'fresh worker started old scope despite unchanged corrected source'

