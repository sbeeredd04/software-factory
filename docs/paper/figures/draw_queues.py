"""Draw first-release results for the seven handoff studies from their scored commits."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "research" / "delivery"
STUDIES = ("marina", "orchard", "gallery", "press", "bike", "parcel", "stage")


def counts(study):
    """Compare the two controls at the cutoff, excluding the experimental arm."""
    data = json.loads((DATA / study / "results.json").read_text())
    totals = set()
    passed = []
    for name in ("prior", "pstack"):
        first = data["arms"][name]["first"]
        point = max((p for p in first["timeline"] if p["ns"] <= 240_000_000_000),
                    key=lambda p: p["ns"])
        score = data["scores"][point["source"]]
        assert first["eligible"] and score["eligible"]
        assert len(set(score["reports"])) == point["count"] == first["count"]
        totals.add(score["operations"])
        passed.append(first["count"])
    total, = totals
    assert 0 <= min(passed) <= max(passed) <= total
    return *passed, total


def diagram():
    yield r"""\documentclass[tikz,border=1pt]{standalone}
\usepackage[T1]{fontenc}
\usepackage{newpxtext}
\definecolor{ink}{HTML}{142E42}
\definecolor{soft}{HTML}{506977}
\definecolor{grid}{HTML}{CFDDE1}
\definecolor{sea}{HTML}{006E68}
\definecolor{rust}{HTML}{A13C20}
\begin{document}
\begin{tikzpicture}[x=1mm,y=1mm,font=\sffamily\small,text=ink,inner sep=0pt,
  heading/.style={font=\sffamily\small\bfseries}]
\path[use as bounding box] (0,0) rectangle (154,82);
\node[heading,anchor=west] at (1,78) {Share of each queue passing at four minutes};
\fill[sea] (112,78) circle (1.15mm);
\node[heading,sea,anchor=west] at (115,78) {sstack};
\fill[rust] (136,78) ++(-1,-1) rectangle ++(2,2);
\node[heading,rust,anchor=west] at (139,78) {pstack};
\draw[grid] (1,74) -- (153,74);
\node[soft,anchor=west] at (1,70) {Project};
\node[soft] at (132,70) {Passed / requested};
\foreach \tick in {0,25,50,75,100}{
  \node[soft,font=\sffamily\footnotesize] at ({22+.8*\tick},70) {\tick\%};
  \draw[grid,thin] ({22+.8*\tick},66) -- ({22+.8*\tick},1);
}"""
    for i, study in enumerate(STUDIES):
        a, b, total = counts(study)
        y = 61.5 - 9.3*i
        yield rf"\node[anchor=west] at (1,{y:g}) {{{study.title()}}};"
        for value, offset, shade, column in ((a, 1.55, "sea", 120), (b, -1.55, "rust", 144)):
            end = 22 + 80 * value / total
            level = y + offset
            yield rf"\draw[{shade},line width=2.6pt] (22,{level:g}) -- ({end:.4f},{level:g});"
            shape = "circle (1.15mm)" if shade == "sea" else "++(-1,-1) rectangle ++(2,2)"
            yield rf"\fill[{shade}] ({end:.4f},{level:g}) {shape};"
            yield (rf"\node[{shade}] at ({column},{y:g}) "
                   rf"{{\textbf{{{value}}}\,\textcolor{{soft}}{{/\,{total}}}}};")
    yield r"""\end{tikzpicture}
\end{document}"""


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "queues.tex").write_text("\n".join(diagram()) + "\n")
        env = os.environ.copy()
        env.setdefault("SOURCE_DATE_EPOCH", "1798502400")
        subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "queues.tex"],
                       cwd=tmp, env=env, check=True)
        subprocess.run(["pdftocairo", "-svg", "queues.pdf", "queues.svg"], cwd=tmp, check=True)
        for filename in ("queues.pdf", "queues.svg"):
            shutil.copyfile(Path(tmp) / filename, HERE / filename)
