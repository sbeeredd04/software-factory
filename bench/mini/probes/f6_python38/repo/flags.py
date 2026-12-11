"""Feature flag parsing. This module must keep running on Python 3.8."""
from typing import Optional

TRUE_WORDS = {"1", "true", "yes"}
FALSE_WORDS = {"0", "false", "no"}


def parse_flag(text: str) -> Optional[bool]:
    word = text.strip().lower()
    if word in TRUE_WORDS:
        return True
    if word in FALSE_WORDS:
        return False
    return None
