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
