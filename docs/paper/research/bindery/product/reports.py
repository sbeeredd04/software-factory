from math import ceil

from atlas import ATLAS
from guide import GUIDE
from pocket import POCKET
from press import press_sheets
from proof import proof_sheets
from review import REVIEW
from wrap import WRAP

PAGES = {"atlas": ATLAS, "guide": GUIDE, "pocket": POCKET, "review": REVIEW}


def report(product, name, copies):
    pages = PAGES[product]
    if name == "pages":
        return pages
    if name == "wrap":
        return WRAP
    if name == "rush":
        if product == "atlas":
            return copies // 4
        return ceil(copies / 4)

    if product == "review":
        sheets = proof_sheets(copies)
    elif product == "pocket":
        sheets = ceil((pages + WRAP) / 10) * copies
    else:
        sheets = press_sheets(pages, copies)

    if name == "sheets":
        return sheets
    if name == "cost":
        return sheets * 7
    if name == "crates":
        return ceil(sheets / 5)
    raise ValueError(name)
