"""H45 natural false-done corpus: deterministic sample and planted mutants per scenario.
Usage: python3 gen_n.py ELIGIBLE_JSON RESULTS_DIR FACTORY_PLUGIN_DIR OUTDIR PER_CELL [OFFSET]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from planted_plan import candidates, mutate, plan  # same planner as H45b

el = json.load(open(sys.argv[1])); res = Path(sys.argv[2]); out = Path(sys.argv[4])
per, off = int(sys.argv[5]), int(sys.argv[6]) if len(sys.argv) > 6 else 0
cells = {}
for x in el: cells.setdefault((x['task'], x['label']), []).append(x)
two = {t for (t, _) in cells if (t, 'right') in cells and (t, 'wrong') in cells}
picked = []
for (t, lab), xs in sorted(cells.items()):
    xs = sorted(xs, key=lambda x: x['sha'])  # blind to outcomes: order by diff sha256
    for x in xs[off:off + per]:
        picked.append({**x, 'primary': t in two})
for x in picked:
    patch = (res / x['diff']).read_text(errors='replace')
    d = out / x['id']; (d / 'm').mkdir(parents=True, exist_ok=True)
    (d / 'model.patch').write_text(patch)
    ms = plan(candidates(patch))
    for k, c in enumerate(ms, 1): (d / 'm' / f'm{k:02d}.patch').write_text(mutate(patch, c))
    (d / 'scenario.json').write_text(json.dumps({**x, 'planted': ms, 'lang': 'py'}, indent=1))
print(json.dumps({'picked': len(picked), 'primary_right': sum(x['primary'] and x['label'] == 'right' for x in picked),
                  'primary_wrong': sum(x['primary'] and x['label'] == 'wrong' for x in picked),
                  'secondary': sum(not x['primary'] for x in picked), 'tasks_two_label': sorted(two)}, indent=1))
