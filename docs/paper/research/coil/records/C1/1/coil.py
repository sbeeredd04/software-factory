"""Roll workroom utilities. Functions accept plain Python values."""


def waste(length, cuts):
    return length - sum(cuts)


def charge(length, rate, minimum):
    return max(length * rate, minimum)


def bundles(length, size):
    return (length + size - 1) // size


def tag(material, width):
    return material.upper() + "-" + str(width)


def query(name, data):
    return None


def card(material, width, marks):
    route = "cart" if material == "silk" or width > 80 else "bench"
    if width == 80 and material != "silk":
        route = None
    fields = dict(route=route, grade="sale" if marks <= 1 else "remnant",
                  tag=tag(material, width))
    fields["pending"] = sorted(k for k, v in fields.items() if v is None)
    return fields


def slip(material, width, marks):
    result = card(material, width, marks)
    return [result[key] for key in ("tag", "route", "grade")]


def batches(rows):
    counts = {"bench": 0, "cart": 0}
    for row in rows:
        route = card(*row)["route"]
        if route is not None:
            counts[route] += 1
    return counts
