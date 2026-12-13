import sys


def main():
    align = None
    if "--align" in sys.argv:
        align = sys.argv[sys.argv.index("--align") + 1]
    rows = [line.rstrip("\n").split(",") for line in sys.stdin if line.strip()]
    header, body = rows[0], rows[1:]
    widths = [max(3, max(len(r[i]) for r in rows)) for i in range(len(header))]
    seps = []
    for i, w in enumerate(widths):
        numeric = all(r[i].replace(".", "").lstrip("-").isdigit() for r in body)
        a = align or ("right" if numeric and body else "left")
        seps.append({"right": "-" * (w - 1) + ":", "center": ":" + "-" * (w - 2) + ":"}.get(a, "-" * w))
    out = ["| " + " | ".join(h.ljust(w) for h, w in zip(header, widths)) + " |",
           "| " + " | ".join(seps) + " |"]
    for r in body:
        cells = [c.rjust(w) if s.endswith(":") else c.ljust(w) for c, w, s in zip(r, widths, seps)]
        out.append("| " + " | ".join(cells) + " |")
    print("\n".join(out))


if __name__ == "__main__":
    main()
