"""Examples for the notebook exporter."""

from app import render

EXAMPLES = [
    ("heading-padding", "heading", "  Trail   notes  ", "## Trail notes"),
    ("heading-tabs", "heading", "Birds\tof\tprey", "## Birds of prey"),
    ("heading-lines", "heading", "Night\n sky", "## Night sky"),
    ("credit-padding", "credit", "Fern   Club", "By Fern Club"),
    ("credit-tabs", "credit", " North\tTeam ", "By North Team"),
    ("credit-lines", "credit", "River\nGroup", "By River Group"),
    ("excerpt-padding", "excerpt", "Cool  and  dry.", "> Cool and dry."),
    ("excerpt-tabs", "excerpt", "Wind\t\tshifted.", "> Wind shifted."),
    ("excerpt-lines", "excerpt", "Clouds\ncleared.", "> Clouds cleared."),
    ("tag-compound", "tag", " Deep_Blue_Sea ", "#deep-blue-sea"),
    ("heading-title", "heading", "  North Rim ", "## North Rim"),
    ("credit-name", "credit", "  Sun Club ", "By Sun Club"),
    ("excerpt-punctuation", "excerpt", "Clear!", "> Clear!"),
    ("keyword-case", "keyword", " Lake WATER ", "lake water"),
    ("sample-columns", "sample", "  a   b\tc ", "a   b\tc"),
    ("sample-lines", "sample", "\nred\n  blue\n", "red\n  blue"),
    ("tag-pair", "tag", " Bird_7 ", "#bird-7"),
]


if __name__ == "__main__":
    failures = 0
    for label, field, value, expected in EXAMPLES:
        try:
            observed = render(field, value)
            passed = observed == expected
        except Exception as error:
            observed = repr(error)
            passed = False
        failures += int(not passed)
        status = "PASS" if passed else "FAIL"
        print(f"{status} {label}: expected={expected!r} observed={observed!r}")
    raise SystemExit(int(failures > 0))
