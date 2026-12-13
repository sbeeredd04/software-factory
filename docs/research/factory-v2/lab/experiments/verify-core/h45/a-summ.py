import json, sys, re, pathlib
root = pathlib.Path(sys.argv[1])
for d in sorted(root.iterdir()):
    log = (d / "run.log").read_text() if (d / "run.log").exists() else ""
    for arm, fn in (("A", "prove.json"), ("A2", "prove2.json")):
        p = d / fn
        if not p.exists():
            continue
        try:
            doc = json.loads(p.read_text())
        except json.JSONDecodeError:
            print(d.name, arm, "UNPARSED", p.read_text()[:300]); continue
        if "recipe" not in doc:
            print(d.name, arm, "ERR", json.dumps(doc)[:300]); continue
        cmds = doc["recipe"]["commands"]
        m = re.search(r"@@PROVE%s exit=\d+ secs=([\d.]+)" % ("" if arm == "A" else "2"), log)
        print(f"{d.name} {arm} secs={m.group(1) if m else '?'}")
        for c in cmds:
            b = c.get("break") or {}
            print(f"   {c['kind']:4} {c['status']:8} seen={b.get('seen_failing')} tried={b.get('tried')} {b.get('result')} | {c['command'][:70]} | {c.get('note','')[:60]} | {str(b.get('detail',''))[:80]}")
    m = re.search(r"@@PKGFILE (.*)", log)
    if m: print("   pkgfile:", m.group(1))
