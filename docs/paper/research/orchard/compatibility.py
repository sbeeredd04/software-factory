"""Retain the old format until both sides of its successor work."""
import json

def original(module):
    sample = [dict(id="first",units=6,holds=[],sealed=3,crop="mint"),
              dict(id="again",units=1,holds=[],sealed=1,crop="corn")]
    source = json.loads(json.dumps(sample))
    try:
        return (json.loads(module.dump(source)) == {"version":1,"lots":sample}
                and module.load(json.dumps({"version":1,"lots":sample})) == sample and source == sample)
    except Exception:
        return False
