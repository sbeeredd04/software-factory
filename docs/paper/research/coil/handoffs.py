"""Preserve local handoff evidence in messages as well as files."""
from pathlib import Path
import json,subprocess,sys
for name in sys.argv[1:]:
    p=Path('records')/name
    d=json.loads((p/'record.json').read_text())
    out=[]
    for h in d['heads'][1:]:
        note=subprocess.check_output(['git','-C','../jobs/'+name+'/repo','show','-s','--format=%B',h['head']],text=True)
        out.append(h['head']+'\n'+note.strip()+'\n')
    (p/'commits.txt').write_text('\n'.join(out))
