"""Render Relay's release clocks from the independent scored snapshots."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def diagram(study):
    rows = []
    add = rows.append
    add(r"""\documentclass[tikz,border=1pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{newpxtext}
\definecolor{ink}{HTML}{142E42}
\definecolor{soft}{HTML}{506977}
\definecolor{sea}{HTML}{006E68}
\definecolor{rust}{HTML}{A13C20}
\definecolor{mist}{HTML}{EFF4F7}
\begin{document}
\begin{tikzpicture}[x=1mm,y=1mm,font=\sffamily\small,text=ink]
\path[use as bounding box] (0,0) rectangle (154,88);
\node[anchor=west,font=\sffamily\bfseries] at (0,84) {When did the first passing version arrive?};
\node[anchor=east,text=soft] at (154,84) {Seconds from each start};
\fill[sea] (3,76) circle (.94);
\node[anchor=west] at (5,76) {All product checks pass};
\draw[rust,line width=.6pt,dashed] (62,74) -- (62,78);
\node[anchor=west] at (64,76) {Inbox delivery};
\draw[ink,line width=.7pt] (103,74) -- (103,78);
\node[anchor=west] at (105,76) {Worker interrupted};""")
    for index, (label, rowspec, event) in enumerate((
            ("1. Fill", "Ruling",180),("2. Quote", "Patch",300),
            ("3. Gate", "Correction",180),("4. Settle", "Callback",480))):
        x = 30 + index*31.5
        center = x+14
        add(rf"\node[font=\sffamily\bfseries\small] at ({center},67) {{{label}}};")
        add(rf"\node[font=\sffamily\footnotesize,text=rust] at ({center},62) {{{rowspec} {event} s}};")
        add(rf"\fill[mist,rounded corners=3pt] ({x-1},11) rectangle ({x+29},58);")
        for seconds, style in [(event,"rust,dashed")] + ([(300,"ink")] if index == 3 else []):
            mark = x+28*seconds/900
            add(rf"\draw[{style},line width=.55pt] ({mark},12) -- ({mark},57);")
        for n, (key,name) in enumerate((("C","sstack"),("D","pstack"),("B","Vanilla"),("A","Short brief"))):
            v = study["slots"][key]["diagnostics"][index]["first_all_s"]
            y = 51-11*n
            if index == 0:
                add(rf"\node[anchor=west] at (0,{y}) {{{name}}};")
            add(rf"\draw[soft!60,line width=.45pt] ({x},{y}) -- ({x+28},{y});")
            if v is None:
                add(rf"\node[fill=mist,text=rust] at ({center},{y}) {{Missed}};")
            else:
                at = x+28*v/900
                anchor = "west" if v < 570 else "east"
                offset = 1.5 if v < 570 else -1.5
                add(rf"\fill[sea] ({at},{y}) circle (1.02);")
                add(rf"\node[anchor={anchor},fill=mist,inner sep=1pt,font=\sffamily\footnotesize\bfseries] at ({at+offset},{y}) {{{round(v)}}};")
        add(rf"\node[anchor=west,inner sep=0,text=soft,font=\sffamily\footnotesize] at ({x},7) {{0}};")
        add(rf"\node[anchor=east,inner sep=0,text=soft,font=\sffamily\footnotesize] at ({x+28},7) {{900}};")
    add(r"""\end{tikzpicture}
\end{document}""")
    return "\n".join(rows)+"\n"


if __name__ == "__main__":
    data = json.loads((HERE.parent/"research/horizon/live/results.json").read_text())
    (HERE/"relay.tex").write_text(diagram(data))
