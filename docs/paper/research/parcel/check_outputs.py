"""Check saved source snapshots in temporary folders. Run only on trusted material."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from replay import HERE, read


def check(case, sources):
    with tempfile.TemporaryDirectory() as temp:
        base = Path(temp)
        for name, content in sources.items():
            assert name.startswith('app/') and '..' not in Path(name).parts and name.endswith('.py')
            path = base / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(content)
        r = subprocess.run([sys.executable,'-B',HERE/'score.py',case,base],capture_output=True,text=True,timeout=20)
        return json.loads(r.stdout)


if __name__ == '__main__':
    for case in 'abcdef':
        seed = HERE / 'fixtures' / case
        source = {str(p.relative_to(seed)):p.read_text() for p in (seed/'app').rglob('*.py')}
        result = check(case, source)
        assert not result['all_ok'] and all(c['ok'] for c in result['checks'] if c['kind']=='protected')
    for r in read('results.json'):
        for stage in ('submitted','first'):
            result = check(r['case'], read('outputs/'+r['person']+'/'+stage+'.json'))
            assert result['all_ok'] and result['passed'] == 11
    print('6 faulty seeds detected and 24 snapshots accepted')
