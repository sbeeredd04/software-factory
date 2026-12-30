"""Draw vector exhibits from the frozen public records, without running a trial."""
from pathlib import Path
import json
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent / "research"


def read(name):
    return json.loads((DATA / (name + ".json")).read_text())


def ship():
    prior = read("ship-before")["cli_probes"]
    current = read("ship")["cli_probes"]
    fields = ["absent", "null", "empty", "spaces", "embedded_space", "boolean", "integer", "list", "object"]
    labels = ["Absent", "Null", "Empty", "Spaces", "a b", "Bool", "Int", "List", "Object"]
    yield r"\path[use as bounding box] (0,0) rectangle (166,48);"
    for i, label in enumerate(labels):
        yield rf"\node[font=\sffamily\scriptsize] at ({44+14.3*i},44) {{{label}}};"
    for i, (prefix, probes) in enumerate([("source", prior), ("target", prior),
                                          ("source", current), ("target", current)]):
        y = [35, 26, 14, 5][i]
        side = "Head" if prefix == "source" else "Base"
        period = "Before" if i < 2 else "After"
        yield rf"\node[anchor=west,font=\sffamily\small] at (0,{y}) {{{period} / {side}}};"
        for j, key in enumerate(fields):
            verdict = probes[f"{prefix}_pair_{key}"]["verdict"]
            assert verdict in {"ship", "hold"}
            fill, color = ("rust", "white") if verdict == "ship" else ("pale", "sea")
            x = 44 + 14.3*j
            yield rf"\fill[{fill},rounded corners=1.3pt] ({x-6.6:.1f},{y-4}) rectangle ++(13.2,8);"
            yield rf"\node[{color},font=\sffamily\bfseries\scriptsize] at ({x:.1f},{y}) {{{verdict}}};"
    yield r"\draw[line] (1,20) -- (165,20);"


def timeline(shared=False):
    """Compound separate product clocks only at equal elapsed time."""
    if shared:
        rows = [read("delivery/overload")["arms"]]
        group, ticks = "overload", [0, 7, 14, 26]
    else:
        by_product = read("delivery/results")["products"]
        rows = [by_product[p] for p in ("dispatch", "kiosk")]
        group, ticks = "dispatch_kiosk", [0, 5, 10, 15, 19]
    summary = read("delivery/deadlines")["groups"][group]
    def x(ns):
        return 11 + 150 * ns / 240_000_000_000
    def y(count):
        return 17 + 36 * count / ticks[-1]
    yield r"\path[use as bounding box] (0,0) rectangle (166,66);"
    title = "One checkout" if shared else "Two clocks"
    yield rf"\node[anchor=west,font=\sffamily\bfseries\small] at (9,61) {{{title}}};"
    for tick in ticks:
        yield rf"\node[anchor=east,soft] at (10,{y(tick):.2f}) {{{tick}}};"
        yield rf"\draw[line] (11,{y(tick):.2f}) -- (161,{y(tick):.2f});"
    for t in [0, 60, 120, 180, 240]:
        u = x(t * 10**9)
        yield rf"\draw[line] ({u},17) -- ({u},53);"
        yield rf"\node[soft] at ({u},12.7) {{{t}\,s}};"
    variant = ("modules", "By module") if shared else ("candidate", "Small commits")
    series = [("sstack", "sstack", "sea,very thick"), ("pstack", "pstack", "rust,thick,dashed"),
              (*variant, "purple,very thick,densely dotted")]
    for i, (arm, label, style) in enumerate(series):
        u = 55 + 32*i
        yield rf"\draw[{style}] ({u},61) -- ++(9,0);"
        yield rf"\node[anchor=west] at ({u+9},61) {{{label}}};"
        changes = []
        for row in rows:
            prev = 0
            for point in row[arm]["observations"]:
                credit = point["credit"]
                if prev != credit:
                    changes.append((point["ns"], credit - prev))
                prev = credit
        path = [r"\draw["+style+"] (11,17)"]
        total = 0
        area = 0
        marks = []
        for ns, delta in sorted(changes):
            total += delta
            area += delta * (240 * 10**9 - ns)
            pos = f"({x(ns):.3f},{y(total):.3f})"
            path.append("-| " + pos)
            if i == 2:
                marks.append(r"\fill[purple] "+pos+" ++(0,1.4) -- ++(1.3,-2.4) -- ++(-2.6,0) -- cycle;")
            elif i == 1:
                marks.append(r"\fill[rust] "+pos+" ++(-.96,-.96) rectangle ++(1.92,1.92);")
            else:
                marks.append(r"\fill[sea] "+pos+" circle (1mm);")
        assert area == summary["arms"][arm]["area_capability_ns"]
        path.append(f"-- (161,{y(total):.3f});")
        yield " ".join(path)
        yield from marks
    for span in summary["observed"]["intervals"]:
        u, v = x(span["start_ns"]), x(span["end_ns"])
        fill, text = {"win": ("sea", "sstack"), "loss": ("rust", "pstack"), "tie": ("pale", "tie")}[span["result"]]
        yield rf"\fill[{fill}] ({u:.3f},0.5) rectangle ({v:.3f},8.3);"
        if v-u > 6:
            if v-u < 11 and text != "tie":
                text = "p" if text == "pstack" else "s"
            ink = "white" if fill != "pale" else "sea"
            yield rf"\node[{ink},font=\sffamily\bfseries\scriptsize] at ({(u+v)/2:.3f},4.4) {{{text}}};"


def render(stem, lines, work):
    code = r"""\documentclass[tikz,border=1pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{newpxtext}
\definecolor{ink}{HTML}{142E42}
\definecolor{soft}{HTML}{506977}
\definecolor{line}{HTML}{BCD0D3}
\definecolor{sea}{HTML}{006E68}
\definecolor{rust}{HTML}{A13C20}
\definecolor{purple}{HTML}{624899}
\definecolor{pale}{HTML}{E1F2EC}
\begin{document}
\begin{tikzpicture}[x=1mm,y=1mm,font=\sffamily\footnotesize,text=ink]
""" + "\n".join(lines) + "\n\\end{tikzpicture}\n\\end{document}\n"
    (ROOT / (stem + ".tex")).write_text(code)
    subprocess.run(["pdflatex", "-halt-on-error", "-interaction=batchmode", "-output-directory",
                    str(work), stem + ".tex"], cwd=ROOT, check=True)
    pdf = ROOT / (stem + ".pdf")
    pdf.write_bytes((work / pdf.name).read_bytes())
    subprocess.run(["pdftocairo", "-svg", str(pdf), str(ROOT / (stem + ".svg"))], check=True)


if __name__ == "__main__":
    for stem in ("workflow", "returns", "routes"):
        for fmt in ("svg", "pdf"):
            subprocess.run(["dot", "-Gmargin=0", "-T" + fmt, stem + ".dot", "-o", stem + "." + fmt],
                           cwd=ROOT, check=True)
    with tempfile.TemporaryDirectory() as temp:
        for name, drawing in [("branches", ship()), ("deadlines", timeline()), ("shared", timeline(True))]:
            render(name, drawing, Path(temp))
