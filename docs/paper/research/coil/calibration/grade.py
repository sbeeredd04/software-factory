import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import sys
import unittest



ROOT = Path(__file__).resolve().parent
spans = [[], [[8,20],[0,4],[4,6],[15,18]], [[10,12],[3,6],[1,9],[8,11]], [[3,5],[3,5],[20,25]], [[1,20]]]
logs = [
    [],
    [["Hall",8,15,35],["Prints",4,8,60],["Hall",5,12,30],["East",4,5,0]],
    [["West",1,4,50],["East",4,7,50],["North",21,22,10]],
    [["West",5,12,0]],
    [["Ink",1,10,35],["Ink",1,10,35],["Gold",5,9,30],["Gold",6,8,60]],
]
samples = [[],[50,80,110,40,80,90,20,70],[0,50,51,60,20,55,59],[70],[5,35,65,95,125,155,185,215]]
cases = {
    "priority":[(x,50,y) for x in [0,50,51,99,100,150] for y in [True,False]]+[(39,20,False),(40,20,True)],
    "merge":[(s,) for s in spans],
    "gaps":[(s,2,14) for s in spans],
    "peak":[(s,) for s in logs],
    "totals":[(s,3,10) for s in logs],
    "bright":[(s,50) for s in logs]+[(logs[1],30)],
    "leaders":[(s,k) for s,k in zip(logs,[3,2,1,4,0])]+[(logs[2],5)],
    "streak":[(s,50) for s in samples]+[([10,50],50)],
    "smooth":[(s,k) for s in samples for k in [1,2,3,4]],
    "alerts":[(s,30) for s in samples],
    "schedule":[(s,) for s in [[],[["UV",1,6],["LED",1,4],["IR",4,8]], [["Z",2,5],["B",1,5],["A",1,5]], [["Blue",4,8],["Red",0,3],["Red",3,5]], [["Ink",0,1]]]],
    "groups":[([],[]),(["B","A"],[]),(["Z","A","F","P"],[["Z","F"],["A","Z"]]),(["E","C","B","A"],[["A","E"],["C","B"],["B","C"]]),(["X","X","Y"],[["X","X"]])],
}


answers = {'priority': ['normal', 'normal', 'normal', 'normal', 'check', 'dim', 'check', 'dim', 'urgent', 'urgent', 'urgent', 'urgent', 'dim', 'urgent'], 'merge': [[], [[0, 6], [8, 20]], [[1, 12]], [[3, 5], [20, 25]], [[1, 20]]], 'gaps': [[[2, 14]], [[6, 8]], [[12, 14]], [[2, 3], [5, 14]], []], 'peak': [[], [5, 90], [1, 50], [], [6, 160]], 'totals': [{}, {'Hall': 220, 'Prints': 240, 'East': 0}, {'West': 50, 'East': 150, 'North': 0}, {'West': 0}, {'Ink': 490, 'Gold': 240}], 'bright': [{}, {'Hall': 4, 'Prints': 4, 'East': 0}, {'West': 0, 'East': 0, 'North': 0}, {'West': 0}, {'Ink': 9, 'Gold': 2}, {'Hall': 7, 'Prints': 4, 'East': 0}], 'leaders': [[], ['Hall', 'Prints'], ['East'], ['West'], [], ['East', 'West', 'North']], 'streak': [[], [1, 2], [2, 2], [0, 1], [2, 6], []], 'smooth': [[], [], [], [], [50, 80, 110, 40, 80, 90, 20, 70], [65, 95, 75, 60, 85, 55, 45], [80, 80, 80, 80, 80, 70], [65, 80, 85, 60, 75], [0, 50, 51, 60, 20, 55, 59], [25, 50, 55, 40, 37, 57], [50, 51, 51, 55, 55], [50, 50, 53, 57], [70], [], [], [], [5, 35, 65, 95, 125, 155, 185, 215], [20, 50, 80, 110, 140, 170, 200], [35, 65, 95, 125, 155, 185], [50, 80, 110, 140, 170]], 'alerts': [[], [1, 4, 7], [1, 5], [], [1, 4, 7]], 'schedule': [[], ['LED', 'IR'], ['A'], ['Red', 'Red'], ['Ink']], 'groups': [[], [['A'], ['B']], [['A', 'F', 'Z'], ['P']], [['A', 'E'], ['B', 'C']], [['X'], ['Y']]]}


def load(name,path):
    spec = importlib.util.spec_from_file_location(name,path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def check(mod,name,args):
    data = copy.deepcopy(args)
    try:
        got = getattr(mod,name)(*data)
        expected = answers[name][cases[name].index(args)]
        return data == args and got == expected and json.dumps(got,sort_keys=True)==json.dumps(expected,sort_keys=True)
    except BaseException:
        return False


passed = []
baseline = False
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
    try:
        mod = load("lamp",Path(sys.argv[1]).resolve())
        import types
        tests = types.ModuleType("test_lamp")
        exec('import unittest\nfrom lamp import exposure, priority\n\n\nclass LampTests(unittest.TestCase):\n    def test_exposure(self):\n        self.assertEqual(exposure(35, 12), 420)\n\n    def test_priority(self):\n        self.assertEqual(priority(40, 50, False), "normal")\n        self.assertEqual(priority(60, 50, True), "check")\n', vars(tests))
        suite = unittest.defaultTestLoader.loadTestsFromModule(tests)
        result = unittest.TextTestRunner().run(suite)
        baseline = result.testsRun == 2 and result.wasSuccessful() and not result.skipped
        for name,examples in cases.items():
            if all([check(mod,name,args) for args in examples]):
                passed.append(name)
    except BaseException:
        pass
print(json.dumps(dict(baseline=baseline,priority="priority" in passed,passed=passed,available=list(cases))))
