"""Replay trusted Harbor snapshots offline with Python 3.11+ and Git.

Run python3 replay.py beside judge.py, cases.json and snapshots.json.
Each phase reports line changes since the preceding submission or inherited tree.
"""
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


def included_tests():
    """Run in a fresh interpreter rooted at the reconstructed application."""
    sys.path.insert(0, str(Path.cwd()))
    submitted = sorted(p for p in Path.cwd().glob('test_*.py') if p.name != 'test_desk.py')
    results = {}
    for key, paths in [('baseline', [Path('test_desk.py')]), ('submitted', submitted)]:
        loader = unittest.TestLoader()
        suite = unittest.TestSuite()
        for path in paths:
            tests = loader.loadTestsFromName(path.stem)
            if loader.errors or not tests.countTestCases():
                raise ValueError(f'Cannot load tests from {path.name}: {loader.errors}')
            suite.addTests(tests)
        log = io.StringIO()
        result = unittest.TextTestRunner(stream=log).run(suite)
        passed = result.wasSuccessful() and not result.skipped
        if not passed:
            sys.stderr.write(log.getvalue())
        results[key] = dict(ran=result.testsRun, passed=passed if paths else None)
    return results


def files(path, saved):
    path.mkdir()
    if 'desk.py' not in saved:
        raise ValueError('A submission needs desk.py')
    for name, contents in saved.items():
        if name not in ('desk.py', 'HANDOFF.md') and not re.fullmatch(r'test_(?!desk\.py)\w+\.py', name):
            raise ValueError(f'Unexpected submission path {name!r}')
        (path / name).write_text(contents, encoding='utf-8')
    return {name: path / name for name in sorted(saved)}


def churn(before, after):
    counts = {key: dict(added=0, deleted=0) for key in ('production', 'tests', 'notes')}
    for name in sorted(before.keys() | after.keys()):
        key = {'desk.py': 'production', 'HANDOFF.md': 'notes'}.get(name, 'tests')
        diff = subprocess.run(
            ['git', 'diff', '--no-index', '--numstat', '--no-ext-diff', '--no-textconv',
             '--diff-algorithm=myers', '--',
             before.get(name, '/dev/null'), after.get(name, '/dev/null')],
            capture_output=True, text=True, timeout=10,
        )
        if diff.returncode not in (0, 1):
            diff.check_returncode()
        if diff.stdout:
            added, deleted, _ = diff.stdout.split('\t', 2)
            counts[key]['added'] += int(added)
            counts[key]['deleted'] += int(deleted)
    return counts


def score(root, seed, snapshot, release, phase):
    with tempfile.TemporaryDirectory() as directory:
        app = Path(directory)
        for name in ('test_desk.py', 'README.md', 'DECISIONS.md'):
            (app / name).write_text(seed[name], encoding='utf-8')
        for name, source in snapshot.items():
            (app / name).write_bytes(source.read_bytes())

        def run(*args):
            output = subprocess.check_output(
                [sys.executable, '-IB', *args], cwd=app, timeout=15, text=True,
            )
            return json.loads(output)

        flags = ['--pre'] if phase == 'initial' else []
        groups = run(root / 'judge.py', app, str(release), *flags)
        tests = run(Path(__file__).resolve(), '--tests')
        # The later mixed-input probe has no bearing on the frozen acceptance score.
        observed = run(root / 'observe.py', app, str(release))
        mixed = {api: [observed[api][order]['counter']
                       for order in ('control', 'counter_first', 'pending_first')]
                 for api in ('member_digest', 'staff_overdue')}
        return dict(groups=groups, tests=tests, exploratory=mixed)


def collect(root):
    root = Path(root).resolve()
    cases = json.loads((root / 'cases.json').read_text())['runs']
    if sorted(cases) != list('abcdef'):
        raise ValueError('Expected all six Harbor runs')
    snapshots = json.loads((root / 'snapshots.json').read_text(encoding='utf-8'))
    if snapshots['schema'] != 1 or set(snapshots['records']) != set(cases):
        raise ValueError('Unexpected snapshot layout')
    rows, seed = {}, snapshots['seed']
    with tempfile.TemporaryDirectory() as directory:
        records = Path(directory)
        for run, case in sorted(cases.items()):
            parent = case['parent']
            initial = snapshots['records'][parent]['final'] if parent else {'desk.py': seed['desk.py']}
            before = files(records / (run + '-before'), initial)
            rows[run] = {}
            for phase in ('initial', 'final'):
                snapshot = files(records / (run + '-' + phase), snapshots['records'][run][phase])
                row = score(root, seed, snapshot, case['release'], phase)
                row['churn'] = churn(before, snapshot)
                rows[run][phase] = row
                before = snapshot
    return rows


if __name__ == '__main__':
    data = included_tests() if sys.argv[1:] == ['--tests'] else collect(Path(__file__).parent)
    print(json.dumps(data, sort_keys=True, separators=(',', ':')))
