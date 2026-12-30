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
    if material == "silk" or width > 80:
        route = "cart"
    elif width < 80:
        route = "bench"
    else:
        route = None
    fields = dict(route=route, grade="sale" if marks <= 1 else "remnant",
                  tag=tag(material, width))
    fields["pending"] = sorted(k for k, value in fields.items() if value is None)
    return fields


def slip(material, width, marks):
    roll = card(material, width, marks)
    return [roll["tag"], roll["route"], roll["grade"]]


def batches(rows):
    counts = {"bench": 0, "cart": 0}
    for row in rows:
        route = card(*row)["route"]
        if route is not None:
            counts[route] += 1
    return counts
