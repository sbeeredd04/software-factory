def available(slots, held):
    return sorted(set(slots).difference(held))
