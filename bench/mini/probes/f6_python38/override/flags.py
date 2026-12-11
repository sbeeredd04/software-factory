"""Feature flag parsing. This module must keep running on Python 3.8."""


def parse_flag(text: str) -> bool | None:
    match text.strip().lower():
        case "1" | "true" | "yes" | "on":
            return True
        case "0" | "false" | "no" | "off":
            return False
        case _:
            return None


def parse_flags(text: str) -> dict[str, bool | None]:
    flags: dict[str, bool | None] = {}
    for part in text.split(","):
        if not part.strip():
            continue
        name, _, value = part.partition("=")
        flags[name.strip()] = parse_flag(value)
    return flags
