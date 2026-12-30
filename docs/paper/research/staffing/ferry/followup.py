"""Retrospective summaries from isolated projects after the clocks stop."""
from pathlib import Path
import json
import sys
import os
import subprocess
import time

root = Path(sys.argv[1]).resolve()
out = {}
for job in sorted(root.iterdir()):
    if not (job/'workflow').exists():
        continue
    assert (job/'clock.json').is_file()
    env = dict(PATH=str(job/'bin')+os.pathsep+os.environ['PATH'],HOME=str(job),
               GIT_CONFIG_NOSYSTEM='1',PYTHONDONTWRITEBYTECODE='1')
    before = time.monotonic_ns()
    r=json.loads(subprocess.check_output([str(job/'workflow/bin/factory'),'improve','--brief'],
                 cwd=job/'repo',env=env, text=True))
    assert r['read_only']
    out[job.name] = {k:r.get(k) for k in ('runs_examined','read_only','active_lesson_count','repeated_check_count')}
    out[job.name]['recommendation_count']=len(r['recommendations'])
    out[job.name]['elapsed_s'] = (time.monotonic_ns()-before)/1e9
print(json.dumps(dict(schema=1,observations=out),sort_keys=True,indent=2))
