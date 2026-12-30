from collections import Counter


def audit(rows):
    printed, unknown, defs = {}, set(), {}
    counts = Counter()
    stops = []
    for row in rows:
        label, req, stop, got = (row[x] for x in ("stage", "request", "stop", "actual"))
        sizes, effects = {}, {}
        for job in req["jobs"]:
            name, parts = job["id"], job["parts"]
            assert defs.setdefault(name, job) == job and name not in sizes, label
            sizes[name] = len(parts)
            if job["kind"] == "tiles":
                effects.update({name + "/" + p: [p] for p in parts})
            else:
                assert job["kind"] == "poster"
                effects[name + "/all"] = parts
        assert set(req["receipts"]) <= printed.keys(), label
        unknown.difference_update(req["receipts"])
        eligible = {
            k
            for k, v in effects.items()
            if "foil" not in v or not label.startswith("initial.")
        }
        missing = eligible - printed.keys()
        if stop is not None:
            assert (
                missing == {stop} and got["exit"] == 73 and got["response"] is None
            ), label
            unknown.add(stop)
            stops.append(stop)
        else:
            states = {
                k: "held"
                if k not in eligible
                else "waiting"
                if k in unknown
                else "sent"
                for k in effects
            }
            assert got["exit"] == 0 and got["response"] == dict(
                sizes=sizes, status=states
            ), label
            assert all(type(n) is int for n in got["response"]["sizes"].values())
            counts.update(states.values())
            counts.update(sizes=len(sizes))
        for event in got["prints"]:
            k = event["key"]
            assert k in missing and event == dict(key=k, parts=effects[k]), (
                label,
                event,
            )
            missing.remove(k)
            printed[k] = event["parts"]
        assert not missing, (label, missing)
    assert not unknown
    return len(rows), len(printed), stops, dict(counts)
