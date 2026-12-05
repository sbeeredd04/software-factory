
import re,os,subprocess,json
from pathlib import Path
R=Path('.')
files=subprocess.check_output(['git','ls-files','*.md'],text=True).split()
bad=[]
for f in files:
    p=Path(f); t=p.read_text()
    for m in re.finditer(r'\]\(([^)#\s]+)(#[^)]*)?\)',t):
        u=m.group(1)
        if u.startswith(('http','mailto:')): continue
        tgt=(p.parent/u).resolve()
        if not tgt.exists(): bad.append((f,t[:m.start()].count('\n')+1,u))
    # backtick paths
    for m in re.finditer(r'`((?:plugins|docs|bench|scripts|tests)/[A-Za-z0-9_./<>*-]+)`',t):
        u=m.group(1)
        if '<' in u or '*' in u: continue
        if not Path(u).exists(): bad.append((f,t[:m.start()].count('\n')+1,'bt:'+u))
for b in bad: print(b)
print(len(bad))
