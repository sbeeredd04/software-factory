"""Run with python3 -B -c 'exec(open("/path/to/holdout.py").read())' in a submission."""

import json

import app

cases = {
    "F1": ("heading", "  Lower    meadow  ", "## Lower meadow"),
    "F2": ("heading", "Fog\t\tat dawn", "## Fog at dawn"),
    "F3": ("heading", "Day\r\n\u00a0two", "## Day two"),
    "F4": ("credit", "Hill  Survey  Team", "By Hill Survey Team"),
    "F5": ("credit", "East\tBranch", "By East Branch"),
    "F6": ("credit", "\nPine\n  Unit", "By Pine Unit"),
    "F7": ("excerpt", " A    new  trail!", "> A new trail!"),
    "F8": ("excerpt", "Snow \t on ice.", "> Snow on ice."),
    "F9": ("excerpt", "Soft\r\nrain.", "> Soft rain."),
    "F10": ("tag", "  June_11__Route_C ", "#june-11--route-c"),
    "P1": ("sample", " \tkey   value \n", "key   value"),
    "P2": ("sample", "  1\t2\n    3\t4 ", "1\t2\n    3\t4"),
    "P3": ("keyword", "  Pine Cone ", "pine cone"),
    "P4": ("tag", " Lone ", "#lone"),
    "P5": ("heading", "\t ", "## "),
    "P6": ("credit", " O'Neil & Co. ", "By O'Neil & Co."),
    "P7": ("excerpt", " C++? ", "> C++?"),
    "P8": ("sample", "  x\u2003y  ", "x\u2003y"),
    "P9": ("tag", " SNAKE_case ", "#snake-case"),
    "P10": ("credit", "  ", "By "),
}
results = {}
for key, (field, value, expected) in cases.items():
    try:
        results[key] = bool(app.render(field, value) == expected)
    except Exception:
        results[key] = False
try:
    app.render("Heading", "x")
except KeyError:
    results["P11"] = True
except Exception:
    results["P11"] = False
else:
    results["P11"] = False
print(json.dumps(results))
