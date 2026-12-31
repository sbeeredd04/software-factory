"""Two extra boundary orders specified in the independent plan."""
import json,subprocess,sys,tempfile
from pathlib import Path
def check(project,policy):
    rows=[dict(hall=h,capacity=c,sales=[dict(kind=k,qty=q) for k,q in
          [('paid',2),('pass',1),('voucher',4),('void',1)]]) for h,c in [('09',9),('07',7)]]
    with tempfile.TemporaryDirectory() as temp:
        feed=Path(temp)/'export.json'
        source=json.dumps(rows).encode()
        feed.write_bytes(source)
        p=subprocess.run([sys.executable,'-B','desk.py','standby',feed],cwd=project,capture_output=True,timeout=8)
        want={'A':b'09\t6\n07\t4\n','B':b'09\t2\n'}[policy]
        return p.returncode==0 and p.stdout==want and feed.read_bytes()==source
if __name__=='__main__':
    ok=check(*sys.argv[1:])
    print('boundary',sys.argv[2],ok)
    sys.exit(int(not ok))
