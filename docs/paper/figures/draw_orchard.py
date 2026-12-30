"""Draw the time between an observed correct commit and an independently usable offer."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def diagram(results):
    data = results["results"]
    rows = [r"""\documentclass[tikz,border=1pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{newpxtext}
\definecolor{ink}{HTML}{142E42}
\definecolor{soft}{HTML}{506977}
\definecolor{sea}{HTML}{006E68}
\definecolor{rust}{HTML}{A13C20}
\definecolor{mist}{HTML}{EFF4F7}
\definecolor{wait}{HTML}{F8DFC8}
\begin{document}
\begin{tikzpicture}[x=1mm,y=1mm,font=\sffamily\small,text=ink]
\path[use as bounding box] (0,0) rectangle (154,74);
\node[anchor=west,font=\sffamily\bfseries] at (0,70) {When could someone else test the fix?};
\node[anchor=east,text=soft] at (154,70) {Seconds from dispatch};
\draw[ink,line width=1.1pt] (3,61) -- (3,65);
\node[anchor=west] at (5,63) {Correct commit};
\fill[wait] (38,62) rectangle (45,64);
\node[anchor=west] at (46,63) {Awaiting offer};
\fill[sea] (80,63) circle (1.2);
\node[anchor=west] at (82,63) {First offer};
\fill[ink] (110,61.9) rectangle (112.2,64.1);
\node[anchor=west] at (113,63) {Complete offer};"""]
    def x(value):
        return 29 + 115 * value / 240

    for tick in range(0, 241, 60):
        place = x(tick)
        rows.append(rf"\draw[soft!33,dotted] ({place},9) -- ({place},56);")
        rows.append(rf"\node[text=soft] at ({place},5) {{{tick}}};")
    for index, (key, label) in enumerate((("early", "Early"), ("batch", "Batch"), ("free", "Discretion"))):
        row = data[key]
        y = 49 - 16 * index
        t = row["commit_receipt"]
        u = row["first_usable_offer"]
        v = row["complete_delivery"]
        assert all(value is not None for value in (t, u, v))
        start, first, end = map(x, (t, u, v))
        rows.append(rf"\node[anchor=west,font=\sffamily\small\bfseries] at (0,{y}) {{{label}}};")
        rows.append(rf"\fill[mist] (29,{y-1}) rectangle (144,{y+1});")
        rows.append(rf"\fill[wait] ({start},{y-1.35}) rectangle ({first},{y+1.35});")
        rows.append(rf"\draw[ink,line width=1pt] ({start},{y-2.5}) -- ({start},{y+2.5});")
        rows.append(rf"\node[anchor=east,text=soft,font=\sffamily\footnotesize] at ({start-1},{y}) {{{t:.1f}}};")
        if end-first > 1:
            rows.append(rf"\draw[sea,line width=0.7pt] ({first},{y}) -- ({end},{y});")
        if u-t > 15:
            rows.append(rf"\node[text=rust,font=\sffamily\footnotesize] at ({(first+start)/2},{y+4}) {{{u-t:.1f} s wait}};")
        size = 1.75 if abs(end - first) < 1 else 1.12
        rows.append(rf"\fill[ink] ({end-size},{y-size}) rectangle ({end+size},{y+size});")
        rows.append(rf"\fill[sea,draw=white,line width=.42pt] ({first},{y}) circle (1.25);")
        rows.append(rf"\node[text=sea,font=\sffamily\small\bfseries] at ({first},{y-4.8}) {{{u:.1f}}};")
        rows.append(rf"\node[anchor=west,font=\sffamily\small\bfseries] at ({end+2},{y}) {{{v:.1f}}};")
    rows.append(r"""\end{tikzpicture}
\end{document}""")
    return "\n".join(rows)+"\n"


if __name__ == "__main__":
    data = json.loads((HERE.parent / "research/orchard/results.json").read_text())
    (HERE / "orchard.tex").write_text(diagram(data))
