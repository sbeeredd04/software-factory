def shortage(values):
    return sum(-n for n in values if n < 0)
