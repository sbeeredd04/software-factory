"""Printable fields for depot exports."""


def depot_csv(code, city):
    return ",".join((code, city))
