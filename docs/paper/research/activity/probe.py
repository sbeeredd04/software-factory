"""Compare normal stop attempts on equal, timestamp-only and unrelated changes in a temporary repo."""
import json,os,subprocess,sys,tempfile
from pathlib import Path
cli = str(Path(sys.argv[1]).resolve())
env = {**os.environ, "GIT_CONFIG_GLOBAL":os.devnull, "GIT_CONFIG_NOSYSTEM":"1", "PYTHONDONTWRITEBYTECODE":"1", "CLAUDE_CODE_SESSION_ID":"pilot-host"}
def probe(phase):
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        def cmd(*args, stdin=None):
            r=subprocess.run(args, cwd=p,env=env,input=stdin,capture_output=True,text=True)
            if r.returncode: raise RuntimeError((args,r.stdout[:360],r.stderr[:180]))
            return r.stdout
        cmd("git","init","-q","-b","main")
        cmd("git","config","user.name","Pilot")
        cmd("git","config","user.email","pilot@example.invalid")
        (p/"stock.py").write_text("def inventory(items): return len(items)\n")
        cmd("git","add","stock.py")
        cmd("git","commit","-qm","Initial inventory")
        cmd(cli,"setup")
        cmd(cli,"setup","--commit")
        started=cmd(cli,"begin","stock","--session","pilot-host","--lane","full" if phase=="plan" else "fast","--ask","Fix inventory counting blank SKUs in stock.py. Do not change other files.")
        assert json.loads(started)["phase"]==("plan" if phase=="plan" else "build")
        if phase in ("verify","parked"):
            opts=["--question","Which locations are in scope?"] if phase=="parked" else []
            cmd(cli,"run","advance","stock",phase,"--session","pilot-host",*opts)
        def state():
            item=json.loads(cmd(cli,"run","list"))["runs"][0]
            return (item["phase"],item["attempts"],len(item["history"]))
        before=state()
        assert before[0]==phase
        def stop(active=True):
            raw=cmd(cli,"stop",stdin=json.dumps(dict(session_id="pilot-host",stop_hook_active=active,last_assistant_message="Still working.")))
            return json.loads(raw).get("decision") if raw.strip() else 'allow'
        out={"initial":stop(False),"no_change":stop()}
        note=p/"unrelated.txt"
        sequence=[]
        for i in range(5):
            note.write_text(f"Observation {i}\n")
            sequence.append(stop())
        out['unrelated_updates']=sequence
        out['no_change_after_notes']=stop()
        stamp=note.stat().st_mtime_ns
        sequence=[]
        for i in range(5):
            os.utime(note,ns=(stamp,stamp+1000000*(i+1)))
            sequence.append(stop())
        out['timestamp_only']=sequence
        out['final_no_change']=stop()
        out['stock_unchanged']=not bool(cmd('git','diff','HEAD','--','stock.py'))
        out['phase_attempts_and_history_unchanged']=before==state()
        return out

if __name__=='__main__':
    import concurrent.futures
    phases=['plan','build','verify','parked']
    with concurrent.futures.ThreadPoolExecutor(4) as workers:
        print(json.dumps(dict(zip(phases,workers.map(probe,phases))),indent=2))
