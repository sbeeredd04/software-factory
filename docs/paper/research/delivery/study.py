"""Replay the bundled local delivery trials and the written adoption rule."""
import json
from pathlib import Path

from score import HERE, TIMES, encode, fingerprint, replay, score


def product_files(fixture):
    return [fixture / "request.md", fixture / "oracle.py", fixture / "repo" / "README.md",
            *sorted((fixture / "repo").glob("*.py"))]


def compare(products):
    controls = ("sstack", "pstack", "candidate")
    totals = {key: [sum(products[name][key]["scores"][i] for name in ("dispatch", "kiosk"))
                    for i in range(len(TIMES))] for key in controls}
    earlier = {key: sum(seq[:-1]) for key, seq in totals.items()}
    preserves = all(
        products[p]["candidate"]["scores"][-1] >= products[p]["sstack"]["scores"][-1]
        and products[p]["candidate"]["observations"]
        and all(s["legacy"] and s["original"] for s in products[p]["candidate"]["observations"])
        for p in ("dispatch", "kiosk")
    )
    return {"totals": totals, "early_counts": earlier, "preserves": preserves,
            "retain_for_further_testing": preserves and earlier["candidate"] > earlier["sstack"]}


def run(records: Path):
    products, inputs = {}, {}
    for product in ("rental", "dispatch", "kiosk"):
        fixture = HERE / "fixtures" / product
        inputs[product] = {str(p.relative_to(fixture)): fingerprint(p.read_text())
                           for p in product_files(fixture)}
        base = score(fixture, {p.name: p.read_text() for p in (fixture / "repo").glob("*.py")})
        if not (base["original"] and base["legacy"] and base["submitted"]) or base["passed"]:
            raise ValueError("Broken or already solved baseline: " + product)
        products[product] = {}
        for key in ("sstack", "pstack", "candidate"):
            if product == "rental" and key == "candidate":
                continue
            record = records / (product + "-" + key + ".json")
            products[product][key] = replay(fixture, json.loads(record.read_text()), records / "sources")
    return {"schema": 1, "inputs": inputs, "seconds": list(TIMES), "products": products,
            "comparison": compare(products)}


if __name__ == "__main__":
    print(encode(run(HERE / "records")), end="")
