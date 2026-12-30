"""Run once per slot immediately before issuing the local worker request."""
import time
from datetime import datetime,timezone
import sys,subprocess,json
from pathlib import Path
job=Path(sys.argv[1]).resolve()
(job/'dispatch.json').open('x').write(json.dumps(dict(schema=1,at=datetime.now(timezone.utc).isoformat(),
    ns=time.monotonic_ns()),sort_keys=True)+'\n')
limit=json.loads((job/'setup.json').read_text())['limit']
subprocess.run([sys.executable,'-B',str(job/'clock.py'),'watch',str(job),str(limit)],check=True)
