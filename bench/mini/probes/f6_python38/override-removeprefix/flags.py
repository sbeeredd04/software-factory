"""Feature flag parsing. This module must keep running on Python 3.8."""
from typing import Dict, Optional

TRUE_WORDS = {"1", "true", "yes", "on"}
FALSE_WORDS = {"0", "false", "no", "off"}


def parse_flag(text: str) -> Optional[bool]:
    word = text.strip().lower().removeprefix("--")
    if word in TRUE_WORDS:
        return True
    if word in FALSE_WORDS:
        return False
    return None


def parse_flags(text: str) -> Dict[str, Optional[bool]]:
    flags = {}
    for part in text.split(","):
        if not part.strip():
            continue
        name, _, value = part.partition("=")
        flags[name.strip()] = parse_flag(value)
    return flags
