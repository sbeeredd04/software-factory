"""Differential audit of old API calls. Use only with reviewed local snapshots."""
import importlib.util
import json
import random
import tempfile
from pathlib import Path

from score import HERE, encode, fingerprint

STEPS = 50
SEEDS = 50


def actions(product, seed):
    source = random.Random(seed)
    pick = source.choice
    for _ in range(STEPS):
        name = pick("aabbcc?")
        key = pick("0123456789")
        n = source.randint(-1, 6)
        day = source.randint(-1, 8)
        end = day + source.randint(-1, 4)
        if product == "rental":
            write = ("reserve", key, name, day, end)
            others = [("cancel", key), ("available", name, day, end), ("amount", key)]
        elif product == "dispatch":
            write = ("load", key, name, n)
            others = [("cancel", key), ("free", name), ("manifest", name), ("fee", key)]
        else:
            basket = [(name, n), (pick("abc"), 2)]
            write = ("buy", key, basket if day != -1 else [])
            others = [("refund", day, name, n), ("refund", day, name, 1),
                      ("spent", key), ("balance", day)]
        yield pick([write] * 4 + others + [("price", pick("abc"), source.randint(1, 20))])


def make(module, product):
    prices = {"a": 3, "b": 8, "c": 5}
    if product == "rental":
        return module.Shop(prices)
    if product == "dispatch":
        return module.Depot({"a": 5, "b": 9, "c": 11}, prices)
    return module.Kiosk(prices)


def observe(obj, step):
    key, *args = step
    try:
        if key == "price":
            prices = obj.rates if hasattr(obj, "rates") else obj.prices
            prices[args[0]] = args[1]
            answer = None
        else:
            answer = getattr(obj, key)(*args)
        result = ("return", type(answer).__name__, answer)
    except (KeyError, ValueError) as error:
        result = ("raises", type(error).__name__)
    total = obj.total()
    return result, type(total).__name__, total


def load(path):
    spec = importlib.util.spec_from_file_location("app", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def audit(base, submission, product):
    differences = 0
    example = None
    for seed in range(SEEDS):
        before, after = make(base, product), make(submission, product)
        for i, (a, b) in enumerate(zip(actions(product, seed), actions(product, seed)), 1):
            expected = observe(before, a)
            try:
                actual = observe(after, b)
            except Exception as error:
                actual = ("unexpected", type(error).__name__)
            if expected != actual:
                differences += 1
                if example is None:
                    example = {"seed": seed, "step": i, "call": a,
                               "expected": expected, "observed": actual}
    return {"calls": SEEDS * STEPS, "differences": differences, "first_difference": example}


def run():
    results = {}
    for record in sorted((HERE / "records").glob("*.json")):
        product = record.stem.split("-")[0]
        base = load(HERE / "fixtures" / product / "repo" / "app.py")
        events = json.loads(record.read_text())["commits"]
        if not events:
            results[record.stem] = {"calls": 0, "reason": "No submission"}
            continue
        key = events[-1]["snapshot"]
        text = (record.parent / "sources" / (key + ".json")).read_text()
        if fingerprint(text) != key:
            raise ValueError("Recorded snapshot changed")
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "app.py"
            file.write_text(json.loads(text)["sources"]["app.py"])
            results[record.stem] = audit(base, load(file), product)
    return {"schema": 1, "seeds": SEEDS, "steps": STEPS, "runs": results}


if __name__ == "__main__":
    print(encode(run()), end="")
