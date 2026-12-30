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

    return {
        "route": route,
        "grade": "sale" if marks <= 1 else "remnant",
        "tag": tag(material, width),
        "pending": ["route"] if route is None else [],
    }


def slip(material, width, marks):
    info = card(material, width, marks)
    return [info["tag"], info["route"], info["grade"]]


def batches(rows):
    counts = {"bench": 0, "cart": 0}
    for row in rows:
        route = card(*row)["route"]
        if route is not None:
            counts[route] += 1
    return counts
