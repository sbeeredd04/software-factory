from itertools import product
from pathlib import Path
import json
import random
import shutil
import sys
root = Path(__file__).resolve().parent
units=list(product(("first","second"),("common","separate"),(False,True),(False,True)))
random.Random(2729).shuffle(units)
plan={}
for i,(app,version,noise,advice) in enumerate(units,1):
    key=f"t{i:02d}"
    job=Path(sys.argv[1])/key
    shutil.copytree(root/app/version,job)
    shutil.copyfile(root/"clock.py",job/"clock.py")
    files=[root/"request.txt"]
    if noise:
        files.append(root/app/"history.txt")
    if advice:
        files.append(root/"advice.txt")
    (job/"task.txt").write_text("\n".join(x.read_text() for x in files))
    plan[key]=dict(product=app,version=version,noise=noise,advice=advice)
print(json.dumps(dict(schema=1,trials=plan),indent=2,sort_keys=True))
