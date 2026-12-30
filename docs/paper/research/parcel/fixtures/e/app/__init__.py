"""Label reconciliation at shift close."""

from .accounts import balance, detail
from .register import read_register


def route(labels):
    register = read_register(labels)
    return {
        "bill": {key: balance(group) for key, group in register.items()},
        "rows": detail(register),
    }
