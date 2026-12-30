"""Use the exact local kernel, including uncommitted sources from the original experiment."""
import hashlib,json,sys
from pathlib import Path

here=Path(__file__).resolve().parent
folder=Path(sys.argv[1]).resolve()
pin=json.loads((here/'arms.json').read_text())['digests']['sstack']
manifest={f.relative_to(folder).as_posix():hashlib.sha256(f.read_bytes()).hexdigest()
          for f in sorted(folder.rglob('*')) if f.is_file()
          and not {'.git','__pycache__'}.intersection(f.parts)}
digest=hashlib.sha256((json.dumps(manifest,indent=2,sort_keys=True)+'\n').encode()).hexdigest()
if digest!=pin:
    raise SystemExit("Kernel snapshot differs. Use the plugins/factory folder from the expectations archive.")
print(len(manifest),'files',digest)
